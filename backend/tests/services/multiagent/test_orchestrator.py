import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

import pytest

from app.services.multiagent.orchestrator import compare_cell_multi
from app.services.multiagent.schemas import (
    AnalyzerAOut,
    AnalyzerBOut,
    JudgeOut,
    VerifierOut,
)
from app.services.multiagent.sse import MultiAgentBroadcaster


async def _noop_llm(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return {"content": None, "tool_calls": []}


class _Pub:
    def __init__(self) -> None:
        self.events: list[Any] = []
    async def publish(self, jid: str, e: Any) -> None:
        self.events.append(e)


def _async_seq(start: int = 0) -> Callable[[], Awaitable[int]]:
    counter = {"n": start}

    async def factory() -> int:
        counter["n"] += 1
        return counter["n"]

    return factory


@pytest.mark.asyncio
async def test_compare_cell_happy_path(monkeypatch: pytest.MonkeyPatch) -> None:
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    sem = asyncio.Semaphore(2)

    async def fake_a(**kw: Any) -> AnalyzerAOut:
        return AnalyzerAOut(standard_ref="§6", standard_quote="x", diff="누락", rationale="r")
    async def fake_b(**kw: Any) -> AnalyzerBOut:
        return AnalyzerBOut(sample_size=100, sample_match_pct=20.0, cited_cases=[],
                            stat_rationale="표본 20%", precedent_rationale="관련 판례 없음")
    async def fake_judge(**kw: Any) -> JudgeOut:
        return JudgeOut(consensus="agree", severity="amber", summary="s", recommendation="r")
    async def fake_verifier(**kw: Any) -> VerifierOut:
        return VerifierOut(verdict="pass", flags=[], rewritten=None)

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_judge", fake_judge)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_verifier", fake_verifier)

    cell = {"id": "c1", "clause_text": "...", "dimension_keys": []}
    context: dict[str, Any] = {
        "standards": [], "stats": [], "precedents": [], "law_index": None, "case_no_set": set(),
    }

    result = await compare_cell_multi(
        cell=cell, context=context, broadcaster=bc, cell_sem=sem, llm_call=_noop_llm,
    )
    assert result is not None
    assert result["severity"] == "amber"


@pytest.mark.asyncio
async def test_compare_cell_emits_verdict_and_rewrite_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pub = _Pub()
    bc = MultiAgentBroadcaster(publisher=pub, job_id="j1", seq_factory=_async_seq())
    sem = asyncio.Semaphore(2)

    async def fake_a(**kw: Any) -> AnalyzerAOut:
        return AnalyzerAOut(standard_ref="§6", standard_quote="x", diff="누락", rationale="r")
    async def fake_b(**kw: Any) -> AnalyzerBOut:
        return AnalyzerBOut(sample_size=100, sample_match_pct=20.0, cited_cases=[],
                            stat_rationale="표본 20%", precedent_rationale="관련 판례 없음")
    async def fake_judge(**kw: Any) -> JudgeOut:
        return JudgeOut(consensus="agree", severity="amber", summary="s", recommendation="r")

    verdicts_to_return = ["rewrite", "pass"]

    async def fake_verifier(**kw: Any) -> VerifierOut:
        return VerifierOut(verdict=verdicts_to_return.pop(0), flags=["f"], rewritten=None)

    async def fake_rewrite_judge(**kw: Any) -> JudgeOut:
        return JudgeOut(consensus="agree", severity="amber", summary="s2", recommendation="r2")

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_judge", fake_judge)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_verifier", fake_verifier)
    monkeypatch.setattr("app.services.multiagent.orchestrator.rewrite_judge", fake_rewrite_judge)

    cell = {"id": "c1", "clause_text": "...", "dimension_keys": []}
    context: dict[str, Any] = {
        "standards": [], "stats": [], "precedents": [], "law_index": None, "case_no_set": set(),
    }

    result = await compare_cell_multi(
        cell=cell, context=context, broadcaster=bc, cell_sem=sem, llm_call=_noop_llm,
    )
    assert result is not None

    types = [e.type for e in pub.events]
    assert "agent_verdict" in types
    assert "agent_rewrite" in types

    verdicts = [e.verdict for e in pub.events if e.type == "agent_verdict"]
    assert verdicts[0] == "rewrite"
    assert verdicts[-1] == "pass"

    rewrites = [e for e in pub.events if e.type == "agent_rewrite"]
    assert [e.attempt for e in rewrites] == [1]

    rewrite_idx = next(i for i, e in enumerate(pub.events) if e.type == "agent_rewrite")
    judge_msgs_after = [
        e
        for e in pub.events[rewrite_idx:]
        if e.type == "agent_message" and e.agent_id == "judge"
    ]
    assert judge_msgs_after


@pytest.mark.asyncio
async def test_compare_cell_fails_if_analyzer_a_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    sem = asyncio.Semaphore(2)

    async def fake_a(**kw: Any) -> AnalyzerAOut:
        raise RuntimeError("a fail")
    async def fake_b(**kw: Any) -> AnalyzerBOut:
        return AnalyzerBOut(sample_size=100, sample_match_pct=20.0, cited_cases=[],
                            stat_rationale="표본 20%", precedent_rationale="관련 판례 없음")

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)

    cell = {"id": "c1", "clause_text": "...", "dimension_keys": []}
    context: dict[str, Any] = {
        "standards": [], "stats": [], "precedents": [], "law_index": None, "case_no_set": set(),
    }

    result = await compare_cell_multi(
        cell=cell, context=context, broadcaster=bc, cell_sem=sem, llm_call=_noop_llm,
    )
    assert result is None


@pytest.mark.asyncio
async def test_compare_cell_verifier_non_pass_keeps_judge_verdict(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifier 가 rewrite 를 소진해도 Judge 의 severity 는 버리지 않는다."""
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    sem = asyncio.Semaphore(2)

    async def fake_a(**kw: Any) -> AnalyzerAOut:
        return AnalyzerAOut(standard_ref="§6", standard_quote="x", diff="누락", rationale="r")
    async def fake_b(**kw: Any) -> AnalyzerBOut:
        return AnalyzerBOut(sample_size=100, sample_match_pct=20.0, cited_cases=[],
                            stat_rationale="표본 20%", precedent_rationale="관련 판례 없음")
    async def fake_judge(**kw: Any) -> JudgeOut:
        return JudgeOut(consensus="agree", severity="red", summary="s", recommendation="r")
    async def fake_verifier(**kw: Any) -> VerifierOut:
        return VerifierOut(verdict="rewrite", flags=["잔여 우려"], rewritten=None)
    async def fake_rewrite(**kw: Any) -> JudgeOut:
        judge_out: JudgeOut = kw["judge_out"]
        return judge_out

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_judge", fake_judge)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_verifier", fake_verifier)
    monkeypatch.setattr("app.services.multiagent.orchestrator.rewrite_judge", fake_rewrite)

    cell = {"id": "c1", "clause_text": "...", "dimension_keys": []}
    context: dict[str, Any] = {
        "standards": [], "stats": [], "precedents": [], "law_index": None, "case_no_set": set(),
    }

    result = await compare_cell_multi(
        cell=cell, context=context, broadcaster=bc, cell_sem=sem, llm_call=_noop_llm,
    )
    assert result is not None
    assert result["severity"] == "red"


@pytest.mark.asyncio
async def test_compare_cell_retries_once_on_transient_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """첫 시도가 실패하면 한 번 재시도하고, 재시도가 성공하면 그 결과를 돌려준다."""
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    sem = asyncio.Semaphore(2)
    calls = {"a": 0}

    async def fake_a(**kw: Any) -> AnalyzerAOut:
        calls["a"] += 1
        if calls["a"] == 1:
            raise RuntimeError("transient")
        return AnalyzerAOut(standard_ref="§6", standard_quote="x", diff="누락", rationale="r")
    async def fake_b(**kw: Any) -> AnalyzerBOut:
        return AnalyzerBOut(sample_size=100, sample_match_pct=20.0, cited_cases=[],
                            stat_rationale="표본 20%", precedent_rationale="관련 판례 없음")
    async def fake_judge(**kw: Any) -> JudgeOut:
        return JudgeOut(consensus="agree", severity="amber", summary="s", recommendation="r")
    async def fake_verifier(**kw: Any) -> VerifierOut:
        return VerifierOut(verdict="pass", flags=[], rewritten=None)

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_judge", fake_judge)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_verifier", fake_verifier)

    cell = {"id": "c1", "clause_text": "...", "dimension_keys": []}
    context: dict[str, Any] = {
        "standards": [], "stats": [], "precedents": [], "law_index": None, "case_no_set": set(),
    }

    result = await compare_cell_multi(
        cell=cell, context=context, broadcaster=bc, cell_sem=sem, llm_call=_noop_llm,
    )
    assert result is not None
    assert result["severity"] == "amber"
    assert calls["a"] == 2
