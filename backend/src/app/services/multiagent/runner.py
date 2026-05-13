from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from app.services.multiagent.orchestrator import compare_cell_multi
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.retrieval import RetrievedHits


async def run_comparing_multi(
    *,
    cells: list[dict[str, Any]],
    retrieved: list[RetrievedHits],
    law_index: Any,
    case_no_set: frozenset[str],
    broadcaster: MultiAgentBroadcaster,
    llm_call: Callable,
    cell_inflight_cap: int,
    chroma: Any = None,
) -> list[dict | None]:
    if len(cells) != len(retrieved):
        raise ValueError(f"cells({len(cells)}) vs retrieved({len(retrieved)}) mismatch")
    cell_sem = asyncio.Semaphore(cell_inflight_cap)

    async def _one(cell: dict[str, Any], hit: RetrievedHits) -> dict | None:
        context = {
            "standards": _serialize_top3(hit, "standard"),
            "stats": _serialize_top3(hit, "stat"),
            "precedents": _serialize_top3(hit, "precedent"),
            "law_index": law_index,
            "case_no_set": case_no_set,
            "chroma": chroma,
        }
        return await compare_cell_multi(
            cell=cell,
            context=context,
            broadcaster=broadcaster,
            cell_sem=cell_sem,
            llm_call=llm_call,
        )

    return list(
        await asyncio.gather(*[_one(c, h) for c, h in zip(cells, retrieved, strict=True)])
    )


def _serialize_top3(hit: RetrievedHits | dict, key: str) -> list[dict]:
    if isinstance(hit, dict):
        return hit.get(key, [])
    value = getattr(hit, key, None)
    if value is None:
        return []
    return [{"document_text": value.document_text, "metadata": value.metadata}]
