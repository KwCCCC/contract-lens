from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import chromadb

from app.domain.dim_stat_guide import get_guide
from app.domain.seed_schemas import CaseSeed, StandardSeed, StatSeed
from app.upstage.embed import EMBED_BATCH_SIZE, embed_batch


def _chunks(texts: list[str], n: int) -> Iterator[list[str]]:
    for i in range(0, len(texts), n):
        yield texts[i : i + n]


async def _embed_all(texts: list[str]) -> list[list[float]]:
    out: list[list[float]] = []
    for batch in _chunks(texts, EMBED_BATCH_SIZE):
        vecs = await embed_batch(batch)
        out.extend(vecs)
    return out


async def index_standards_to_chroma(
    client: chromadb.api.ClientAPI,
    rows: list[StandardSeed],
) -> None:
    col = client.get_or_create_collection("standards")
    texts = [f"{r.title}\n{r.text}" for r in rows]
    vecs = await _embed_all(texts)
    ids: list[str] = []
    embeddings: list[list[float]] = []
    metadatas: list[dict[str, Any]] = []
    documents: list[str] = []
    for r, vec, text in zip(rows, vecs, texts, strict=True):
        for dim in r.dimension_keys:
            ids.append(f"{r.base_id}__{dim}")
            embeddings.append(vec)
            metadatas.append(
                {
                    "base_id": r.base_id,
                    "dimension_key": dim,
                    "contract_type": r.contract_type,
                    "source_type": "standard",
                    "source_url": r.source,
                    "source_title": r.title,
                }
            )
            documents.append(text)
    if ids:
        col.upsert(
            ids=ids,
            embeddings=embeddings,  # type: ignore[arg-type]
            metadatas=metadatas,  # type: ignore[arg-type]
            documents=documents,
        )


async def index_precedents_to_chroma(
    client: chromadb.api.ClientAPI,
    rows: list[CaseSeed],
) -> None:
    col = client.get_or_create_collection("precedents")
    texts = [f"{r.court} {r.case_no}\n{r.summary}" for r in rows]
    vecs = await _embed_all(texts)
    ids = [r.id for r in rows]
    metadatas: list[dict[str, Any]] = [
        {
            "id": r.id,
            "dimension_key": r.dimension_key,
            "court": r.court,
            "decided_at_iso": r.decided_at.isoformat(),
            "source_type": "case",
            "source_url": r.source,
            "case_number": r.case_no,
        }
        for r in rows
    ]
    if ids:
        col.upsert(
            ids=ids,
            embeddings=vecs,  # type: ignore[arg-type]
            metadatas=metadatas,  # type: ignore[arg-type]
            documents=texts,
        )


def _format_stat_document_text(r: StatSeed) -> str:
    guide = get_guide(r.dimension_key)
    industry = r.industry or "전체"
    if guide is None:
        return f"{r.dimension_key} {r.value} {industry} ({r.year})"
    primary_key = guide["primary_key"]
    if primary_key not in r.value:
        return (
            f"{r.dimension_key} 통계 자료 부족 (primary_key={primary_key} 없음) "
            f"{industry} ({r.year})"
        )
    primary_val = r.value[primary_key]
    return (
        f"{r.dimension_key} | {guide['label']}={primary_val}{guide['unit']} "
        f"| narrative_type={guide['narrative_type']} | {industry} ({r.year})"
    )


async def index_stats_to_chroma(
    client: chromadb.api.ClientAPI,
    rows: list[StatSeed],
) -> None:
    col = client.get_or_create_collection("stats")
    texts = [_format_stat_document_text(r) for r in rows]
    vecs = await _embed_all(texts)
    ids = [r.id for r in rows]
    metadatas: list[dict[str, Any]] = [
        {
            "id": r.id,
            "dimension_key": r.dimension_key,
            "year": r.year,
            "industry_or_total": r.industry or "all",
            "source_type": "stat",
            "source_url": r.source,
            "value_label": f"{r.dimension_key} {r.industry or '전체'}",
        }
        for r in rows
    ]
    if ids:
        col.upsert(
            ids=ids,
            embeddings=vecs,  # type: ignore[arg-type]
            metadatas=metadatas,  # type: ignore[arg-type]
            documents=texts,
        )
