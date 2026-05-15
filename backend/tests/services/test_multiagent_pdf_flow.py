from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

import pytest

from app.services.multiagent.runner import run_comparing_multi
from app.services.multiagent.schemas import AnalyzerAOut, AnalyzerBOut, JudgeOut, VerifierOut
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.retrieval import RetrievedHits


async def _noop_llm(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return {"content": None, "tool_calls": []}


class _CapturingPublisher:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def publish(self, job_id: str, event: Any) -> None:
        self.events.append(event)


def _async_seq() -> Callable[[], Awaitable[int]]:
    n = {"v": 0}

    async def factory() -> int:
        n["v"] += 1
        return n["v"]

    return factory


@pytest.mark.asyncio
async def test_multi_agent_emits_agent_events_per_cell(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """3 cell x (analyzer A/B parallel + judge + verifier) flow → 각 cell 에 4종 agent_* 이벤트 발생."""

    async def fake_a(
        *,
        cell: Any,
        context: Any,
        broadcaster: Any,
        cell_id: Any,
        llm_call: Any,
        chroma: Any = None,
    ) -> AnalyzerAOut:
        await broadcaster.agent_started(cell_id=cell_id, agent_id="a")
        await broadcaster.agent_done(cell_id=cell_id, agent_id="a", duration_ms=1, status="ok")
        return AnalyzerAOut(standard_ref="§x", standard_quote="q", diff="d", rationale="r")

    async def fake_b(
        *,
        cell: Any,
        context: Any,
        broadcaster: Any,
        cell_id: Any,
        llm_call: Any,
        chroma: Any = None,
    ) -> AnalyzerBOut:
        await broadcaster.agent_started(cell_id=cell_id, agent_id="b")
        await broadcaster.agent_done(cell_id=cell_id, agent_id="b", duration_ms=1, status="ok")
        return AnalyzerBOut(sample_size=100, sample_match_pct=20.0, cited_cases=[], stat_rationale="통계 표본 r", precedent_rationale="판례 r")

    async def fake_judge(
        *,
        cell: Any,
        a_out: Any,
        b_out: Any,
        law_index: Any,
        broadcaster: Any,
        cell_id: Any,
        llm_call: Any,
    ) -> JudgeOut:
        await broadcaster.agent_started(cell_id=cell_id, agent_id="judge")
        await broadcaster.agent_done(cell_id=cell_id, agent_id="judge", duration_ms=1, status="ok")
        return JudgeOut(consensus="agree", severity="amber", summary="s", recommendation="r")

    async def fake_verifier(
        *,
        cell: Any,
        judge_out: Any,
        a_out: Any,
        b_out: Any,
        standards_top3: Any,
        case_no_set: Any,
        broadcaster: Any,
        cell_id: Any,
        llm_call: Any,
    ) -> VerifierOut:
        await broadcaster.agent_started(cell_id=cell_id, agent_id="verifier")
        await broadcaster.agent_done(cell_id=cell_id, agent_id="verifier", duration_ms=1, status="ok")
        return VerifierOut(verdict="pass", flags=[], rewritten=None)

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_judge", fake_judge)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_verifier", fake_verifier)

    pub = _CapturingPublisher()
    bc = MultiAgentBroadcaster(publisher=pub, job_id="job1", seq_factory=_async_seq())

    cells = [{"id": f"c{i}", "clause_text": "x", "dimension_keys": []} for i in range(3)]
    retrieved = [RetrievedHits(standard=None, precedent=None, stat=None) for _ in cells]

    results = await run_comparing_multi(
        cells=cells,
        retrieved=retrieved,
        law_index=None,
        case_no_set=frozenset(),
        broadcaster=bc,
        llm_call=_noop_llm,
        cell_inflight_cap=2,
    )

    assert len(results) == 3
    assert all(r is not None for r in results)

    # agent_started 이벤트를 cell_id 기준으로 묶어서 검증
    by_cell: dict[str, set[str]] = {}
    for ev in pub.events:
        if ev.type == "agent_started":
            by_cell.setdefault(ev.cell_id, set()).add(ev.agent_id)

    assert set(by_cell.keys()) == {"c0", "c1", "c2"}
    for cid, agents in by_cell.items():
        assert agents == {"a", "b", "judge", "verifier"}, f"cell {cid}: {agents}"


@pytest.mark.asyncio
async def test_cell_inflight_cap_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    """cell_inflight_cap=2 → 동시 진행 cell 이 최대 2개를 초과하지 않는다."""
    inflight = {"current": 0, "peak": 0}

    async def fake_a(
        *,
        cell: Any,
        context: Any,
        broadcaster: Any,
        cell_id: Any,
        llm_call: Any,
        chroma: Any = None,
    ) -> AnalyzerAOut:
        inflight["current"] += 1
        inflight["peak"] = max(inflight["peak"], inflight["current"])
        await asyncio.sleep(0.05)
        inflight["current"] -= 1
        return AnalyzerAOut(standard_ref="x", standard_quote="x", diff="x", rationale="x")

    async def fake_b(
        *,
        cell: Any,
        context: Any,
        broadcaster: Any,
        cell_id: Any,
        llm_call: Any,
        chroma: Any = None,
    ) -> AnalyzerBOut:
        return AnalyzerBOut(sample_size=1, sample_match_pct=0.0, cited_cases=[], stat_rationale="통계 x", precedent_rationale="판례 x")

    async def fake_judge(
        *,
        cell: Any,
        a_out: Any,
        b_out: Any,
        law_index: Any,
        broadcaster: Any,
        cell_id: Any,
        llm_call: Any,
    ) -> JudgeOut:
        return JudgeOut(consensus="agree", severity="green", summary="x", recommendation="x")

    async def fake_verifier(
        *,
        cell: Any,
        judge_out: Any,
        a_out: Any,
        b_out: Any,
        standards_top3: Any,
        case_no_set: Any,
        broadcaster: Any,
        cell_id: Any,
        llm_call: Any,
    ) -> VerifierOut:
        return VerifierOut(verdict="pass", flags=[], rewritten=None)

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_judge", fake_judge)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_verifier", fake_verifier)

    class _SilentPub:
        async def publish(self, jid: str, ev: Any) -> None:
            pass

    bc = MultiAgentBroadcaster(publisher=_SilentPub(), job_id="j", seq_factory=_async_seq())

    cells = [{"id": f"c{i}", "clause_text": "x", "dimension_keys": []} for i in range(5)]
    retrieved = [RetrievedHits(standard=None, precedent=None, stat=None) for _ in cells]

    await run_comparing_multi(
        cells=cells,
        retrieved=retrieved,
        law_index=None,
        case_no_set=frozenset(),
        broadcaster=bc,
        llm_call=_noop_llm,
        cell_inflight_cap=2,
    )

    assert inflight["peak"] <= 2, f"peak inflight {inflight['peak']} > cap 2"
