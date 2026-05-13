"""Multi-agent cancel propagation 검증.

compare_cell_multi 및 run_comparing_multi 실행 중
asyncio.CancelledError 발생 시 정상 전파 여부 확인.
"""
from __future__ import annotations

import asyncio

import pytest

from app.services.multiagent.orchestrator import compare_cell_multi
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.multiagent.schemas import AnalyzerAOut


def _async_seq():
    n = {"v": 0}

    async def factory():
        n["v"] += 1
        return n["v"]

    return factory


class _Pub:
    def __init__(self):
        self.events = []

    async def publish(self, jid, ev):
        self.events.append(ev)


async def test_cancel_during_compare_cell_propagates(monkeypatch):
    """asyncio.CancelledError 가 compare_cell_multi 안에서 발생 시 정상 전파."""
    started = asyncio.Event()

    async def slow_a(*, cell, context, broadcaster, cell_id, llm_call, chroma=None):
        await broadcaster.agent_started(cell_id=cell_id, agent_id="a")
        started.set()
        try:
            await asyncio.sleep(60.0)
        except asyncio.CancelledError:
            await broadcaster.agent_done(
                cell_id=cell_id, agent_id="a", duration_ms=0, status="failed"
            )
            raise
        return AnalyzerAOut(
            standard_ref="", standard_quote="", diff="", rationale=""
        )

    async def fake_b(*, cell, context, broadcaster, cell_id, llm_call, chroma=None):
        await broadcaster.agent_started(cell_id=cell_id, agent_id="b")
        try:
            await asyncio.sleep(60.0)
        except asyncio.CancelledError:
            await broadcaster.agent_done(
                cell_id=cell_id, agent_id="b", duration_ms=0, status="failed"
            )
            raise

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", slow_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)

    bc = MultiAgentBroadcaster(
        publisher=_Pub(), job_id="j", seq_factory=_async_seq()
    )
    sem = asyncio.Semaphore(2)
    cell = {"id": "c1", "clause_text": "x", "dimension_keys": []}
    context = {
        "standards": [],
        "stats": [],
        "precedents": [],
        "law_index": None,
        "case_no_set": frozenset(),
    }

    task = asyncio.create_task(
        compare_cell_multi(
            cell=cell,
            context=context,
            broadcaster=bc,
            cell_sem=sem,
            llm_call=lambda m, t: None,
        )
    )

    await asyncio.wait_for(started.wait(), timeout=1.0)

    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


async def test_run_comparing_multi_cancel_propagates_to_all_cells(monkeypatch):
    """run_comparing_multi gather 중 cancel → 모든 cell task 중단."""
    from app.services.multiagent.runner import run_comparing_multi
    from app.services.retrieval import RetrievedHits

    started_count = {"n": 0}
    cancelled_count = {"n": 0}

    async def slow_a(**kw):
        started_count["n"] += 1
        try:
            await asyncio.sleep(60.0)
        except asyncio.CancelledError:
            cancelled_count["n"] += 1
            raise

    async def fake_b(**kw):
        try:
            await asyncio.sleep(60.0)
        except asyncio.CancelledError:
            raise

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", slow_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)

    bc = MultiAgentBroadcaster(
        publisher=_Pub(), job_id="j", seq_factory=_async_seq()
    )
    cells = [
        {"id": f"c{i}", "clause_text": "x", "dimension_keys": []} for i in range(3)
    ]
    retrieved = [
        RetrievedHits(standard=None, precedent=None, stat=None) for _ in cells
    ]

    task = asyncio.create_task(
        run_comparing_multi(
            cells=cells,
            retrieved=retrieved,
            law_index=None,
            case_no_set=frozenset(),
            broadcaster=bc,
            llm_call=lambda m, t: None,
            cell_inflight_cap=3,
        )
    )

    while started_count["n"] < 3:
        await asyncio.sleep(0.01)

    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert cancelled_count["n"] == 3
