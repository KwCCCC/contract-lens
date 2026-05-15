from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from app.config import get_settings
from app.domain.constants import DIMENSION_META
from app.services.classify import ClassifiedClause, DimensionKey
from app.services.retrieval.bm25_index import Bm25Indexes, _tokenize
from app.upstage.embed import embed_batch


@dataclass(frozen=True)
class CollectionHit:
    base_id: str
    chroma_id: str
    metadata: dict[str, Any]
    document_text: str


@dataclass(frozen=True)
class RetrievedHits:
    standard: CollectionHit | None
    precedent: CollectionHit | None
    stat: CollectionHit | None
    precedent_extras: tuple[CollectionHit, ...] = ()


def _rrf_combine(
    dense_ids: list[str],
    bm25_ids: list[str],
    k: int = 60,
) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for rank, doc_id in enumerate(dense_ids, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    for rank, doc_id in enumerate(bm25_ids, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: -x[1])


def _select_priority_dimensions(card_dims: list[DimensionKey]) -> list[DimensionKey]:
    critical = [d for d in card_dims if DIMENSION_META[d]["risk_critical"]]
    return critical if critical else card_dims


def _expand_standards_bm25(
    bm25_top: list[tuple[str, float]],
    base_to_chroma: dict[str, list[str]],
) -> list[tuple[str, float]]:
    expanded: list[tuple[str, float]] = []
    for base_id, score in bm25_top:
        for cid in base_to_chroma.get(base_id, []):
            expanded.append((cid, score))
    return expanded


def _post_standards(
    rrf_ranked: list[tuple[str, float]],
    card_dims: list[DimensionKey],
    metas: dict[str, dict[str, Any]],
    docs: dict[str, str],
) -> CollectionHit | None:
    priority_dims = _select_priority_dimensions(card_dims)
    filtered = [
        (cid, score)
        for cid, score in rrf_ranked
        if metas.get(cid, {}).get("dimension_key") in priority_dims
    ]
    if not filtered:
        return None
    seen_base: set[str] = set()
    for cid, _score in filtered:
        base = metas[cid].get("base_id")
        if base is None or base in seen_base:
            continue
        seen_base.add(base)
        return CollectionHit(
            base_id=base,
            chroma_id=cid,
            metadata=metas[cid],
            document_text=docs.get(cid, ""),
        )
    return None


def _post_precedents(
    rrf_ranked: list[tuple[str, float]],
    card_dims: list[DimensionKey],
    metas: dict[str, dict[str, Any]],
    docs: dict[str, str],
) -> CollectionHit | None:
    priority_dims = _select_priority_dimensions(card_dims)
    for cid, _score in rrf_ranked:
        meta = metas.get(cid)
        if meta is None:
            continue
        if meta.get("dimension_key") not in priority_dims:
            continue
        return CollectionHit(
            base_id=meta.get("id", cid),
            chroma_id=cid,
            metadata=meta,
            document_text=docs.get(cid, ""),
        )
    return None


def _post_precedents_top_k(
    rrf_ranked: list[tuple[str, float]],
    card_dims: list[DimensionKey],
    metas: dict[str, dict[str, Any]],
    docs: dict[str, str],
    k: int,
) -> list[CollectionHit]:
    priority_dims = _select_priority_dimensions(card_dims)
    out: list[CollectionHit] = []
    seen: set[str] = set()
    for cid, _score in rrf_ranked:
        meta = metas.get(cid)
        if meta is None:
            continue
        if meta.get("dimension_key") not in priority_dims:
            continue
        case_no = meta.get("case_number") or meta.get("case_no") or meta.get("id", cid)
        if case_no in seen:
            continue
        seen.add(case_no)
        out.append(CollectionHit(
            base_id=meta.get("id", cid),
            chroma_id=cid,
            metadata=meta,
            document_text=docs.get(cid, ""),
        ))
        if len(out) >= k:
            break
    return out


def _post_stats(
    rrf_ranked: list[tuple[str, float]],
    card_dims: list[DimensionKey],
    metas: dict[str, dict[str, Any]],
    docs: dict[str, str],
) -> CollectionHit | None:
    priority_dims = _select_priority_dimensions(card_dims)
    filtered: list[tuple[str, float, dict[str, Any]]] = []
    for cid, score in rrf_ranked:
        meta = metas.get(cid)
        if meta is None or meta.get("dimension_key") not in priority_dims:
            continue
        filtered.append((cid, score, meta))
    if not filtered:
        return None
    filtered.sort(key=lambda t: (-(int(t[2].get("year", 0))), -t[1]))
    cid, _score, meta = filtered[0]
    return CollectionHit(
        base_id=meta.get("id", cid),
        chroma_id=cid,
        metadata=meta,
        document_text=docs.get(cid, ""),
    )


async def _retrieve_one_collection(
    collection_name: str,
    card: ClassifiedClause,
    qvec: list[float],
    bm25_index: Any,
    bm25_ids: list[str],
    bm25_base_to_chroma: dict[str, list[str]] | None,
    chroma_collection: Any,
    k_each: int = 20,
) -> tuple[CollectionHit | None, list[CollectionHit]]:
    dense_res = chroma_collection.query(
        query_embeddings=[qvec],
        n_results=k_each,
        include=["metadatas", "documents"],
    )
    dense_ids: list[str] = dense_res["ids"][0]
    dense_metas: dict[str, dict[str, Any]] = {
        i: m for i, m in zip(dense_ids, dense_res["metadatas"][0], strict=True)
    }
    dense_docs: dict[str, str] = {
        i: d for i, d in zip(dense_ids, dense_res["documents"][0], strict=True)
    }

    bm25_top: list[tuple[str, float]] = []
    if bm25_index is not None:
        scores = bm25_index.get_scores(_tokenize(card.clause.clause_text))
        top_idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:k_each]
        bm25_top = [(bm25_ids[i], float(scores[i])) for i in top_idx if scores[i] > 0]

    if collection_name == "standards" and bm25_base_to_chroma is not None:
        bm25_top = _expand_standards_bm25(bm25_top, bm25_base_to_chroma)

    settings = get_settings()
    rrf_ranked = _rrf_combine(
        dense_ids, [bid for bid, _ in bm25_top], k=settings.rrf_k
    )
    if not rrf_ranked or rrf_ranked[0][1] < settings.rrf_min_score:
        return None, []

    if collection_name == "standards":
        return _post_standards(rrf_ranked, card.dimension_keys, dense_metas, dense_docs), []
    if collection_name == "precedents":
        top = _post_precedents_top_k(
            rrf_ranked, card.dimension_keys, dense_metas, dense_docs, k=4,
        )
        main = top[0] if top else None
        extras = top[1:] if len(top) > 1 else []
        return main, extras
    if collection_name == "stats":
        return _post_stats(rrf_ranked, card.dimension_keys, dense_metas, dense_docs), []
    return None, []


@dataclass(frozen=True)
class ChromaCollections:
    standards: Any
    precedents: Any
    stats: Any


ItemStartHook = Callable[[ClassifiedClause], Awaitable[None]]
ItemDoneHook = Callable[[ClassifiedClause, int, int], Awaitable[None]]


async def run_retrieving(
    cards: list[ClassifiedClause],
    bm25: Bm25Indexes,
    chroma: ChromaCollections,
    *,
    on_item_start: ItemStartHook | None = None,
    on_item_done: ItemDoneHook | None = None,
) -> list[RetrievedHits]:
    if not cards:
        return []

    queries = [c.clause.clause_text for c in cards]
    query_vecs = await embed_batch(queries)
    qvec_map = dict(zip([c.clause.id for c in cards], query_vecs, strict=True))

    sem = asyncio.Semaphore(get_settings().retrieval_concurrency)
    total = len(cards)
    items_done = 0

    async def retrieve_one(card: ClassifiedClause) -> RetrievedHits:
        nonlocal items_done
        if on_item_start is not None:
            await on_item_start(card)
        async with sem:
            qvec = qvec_map[card.clause.id]
            standard_hit, _ = await _retrieve_one_collection(
                "standards",
                card,
                qvec,
                bm25.standards,
                bm25.standards_ids,
                bm25.standards_base_to_chroma,
                chroma.standards,
            )
            precedent_hit, precedent_extras = await _retrieve_one_collection(
                "precedents",
                card,
                qvec,
                bm25.precedents,
                bm25.precedents_ids,
                None,
                chroma.precedents,
            )
            stat_hit, _ = await _retrieve_one_collection(
                "stats",
                card,
                qvec,
                bm25.stats,
                bm25.stats_ids,
                None,
                chroma.stats,
            )
            hits = RetrievedHits(
                standard=standard_hit,
                precedent=precedent_hit,
                stat=stat_hit,
                precedent_extras=tuple(precedent_extras),
            )
        items_done += 1
        if on_item_done is not None:
            await on_item_done(card, items_done, total)
        return hits

    return await asyncio.gather(*[retrieve_one(c) for c in cards])


__all__ = [
    "ChromaCollections",
    "CollectionHit",
    "ItemDoneHook",
    "ItemStartHook",
    "RetrievedHits",
    "_expand_standards_bm25",
    "_post_precedents",
    "_post_standards",
    "_post_stats",
    "_retrieve_one_collection",
    "_rrf_combine",
    "_select_priority_dimensions",
    "run_retrieving",
]
