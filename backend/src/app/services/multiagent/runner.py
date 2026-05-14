from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from app.services.classify import ClassifiedClause
from app.services.multiagent.loop import LlmCall
from app.services.multiagent.orchestrator import compare_cell_multi
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.retrieval import RetrievedHits

CompareItemHook = Callable[[ClassifiedClause], Awaitable[None]]
CompareItemDoneHook = Callable[[ClassifiedClause, int, int], Awaitable[None]]


async def run_comparing_multi(
    *,
    cells: list[dict[str, Any]],
    retrieved: list[RetrievedHits],
    law_index: Any,
    case_no_set: frozenset[str],
    broadcaster: MultiAgentBroadcaster,
    llm_call: LlmCall,
    cell_inflight_cap: int,
    chroma: Any = None,
    cards: list[ClassifiedClause] | None = None,
    on_compare_item_start: CompareItemHook | None = None,
    on_compare_item_done: CompareItemDoneHook | None = None,
) -> list[dict[str, Any] | None]:
    if len(cells) != len(retrieved):
        raise ValueError(f"cells({len(cells)}) vs retrieved({len(retrieved)}) mismatch")
    if cards is not None and len(cards) != len(cells):
        raise ValueError(f"cards({len(cards)}) vs cells({len(cells)}) mismatch")
    card_list: list[ClassifiedClause | None] = (
        list(cards) if cards is not None else [None] * len(cells)
    )
    cell_sem = asyncio.Semaphore(cell_inflight_cap)
    total = len(cells)
    items_done = 0

    async def _one(
        cell: dict[str, Any], card: ClassifiedClause | None, hit: RetrievedHits
    ) -> dict[str, Any] | None:
        nonlocal items_done
        if card is not None and on_compare_item_start is not None:
            await on_compare_item_start(card)
        context = {
            "standards": _serialize_top3(hit, "standard"),
            "stats": _serialize_top3(hit, "stat"),
            "precedents": _serialize_top3(hit, "precedent"),
            "law_index": law_index,
            "case_no_set": case_no_set,
            "chroma": chroma,
        }
        result = await compare_cell_multi(
            cell=cell,
            context=context,
            broadcaster=broadcaster,
            cell_sem=cell_sem,
            llm_call=llm_call,
        )
        items_done += 1
        if card is not None and on_compare_item_done is not None:
            await on_compare_item_done(card, items_done, total)
        return result

    return list(
        await asyncio.gather(
            *[
                _one(cell, card, hit)
                for cell, card, hit in zip(
                    cells, card_list, retrieved, strict=True
                )
            ]
        )
    )


def _serialize_top3(hit: RetrievedHits | dict[str, Any], key: str) -> list[dict[str, Any]]:
    if isinstance(hit, dict):
        result: list[dict[str, Any]] = hit.get(key, [])
        return result
    value = getattr(hit, key, None)
    if value is None:
        return []
    return [{"document_text": value.document_text, "metadata": value.metadata}]
