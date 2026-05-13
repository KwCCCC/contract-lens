from __future__ import annotations

from typing import Any

from app.upstage.embed import embed_batch


async def query_collection(
    chroma_collection: Any,
    query: str,
    *,
    top_k: int = 3,
    dimension_key: str | None = None,
) -> list[dict[str, Any]]:
    """chroma collection 에 free-form query. dimension_key 주어지면 metadata.dimension_key == 그 값 인 record 만.

    반환: [{"document_text": str, "metadata": dict, "score": float}] (rank 순)
    """
    if not query.strip():
        return []
    [qvec] = await embed_batch([query])
    where: dict[str, Any] | None = None
    if dimension_key is not None:
        where = {"dimension_key": dimension_key}
    raw = chroma_collection.query(
        query_embeddings=[qvec],
        n_results=max(1, top_k),
        where=where,
        include=["metadatas", "documents", "distances"],
    )
    docs = raw.get("documents", [[]])[0] or []
    metas = raw.get("metadatas", [[]])[0] or []
    dists = raw.get("distances", [[]])[0] or [0.0] * len(docs)
    out: list[dict[str, Any]] = []
    for doc, meta, dist in zip(docs, metas, dists, strict=False):
        out.append({
            "document_text": doc or "",
            "metadata": meta or {},
            "score": float(1.0 - dist) if dist is not None else 0.0,
        })
    return out


async def get_by_id(chroma_collection: Any, doc_id: str) -> dict[str, Any] | None:
    raw = chroma_collection.get(ids=[doc_id], include=["metadatas", "documents"])
    docs = raw.get("documents", []) or []
    metas = raw.get("metadatas", []) or []
    if not docs:
        return None
    return {"document_text": docs[0] or "", "metadata": metas[0] or {}}
