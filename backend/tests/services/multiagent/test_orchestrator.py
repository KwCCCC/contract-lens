import asyncio
import pytest

from app.services.multiagent.orchestrator import compare_cell_multi, CellFailedError
from app.services.multiagent.sse import MultiAgentBroadcaster
from app.services.multiagent.schemas import AnalyzerAOut, AnalyzerBOut, JudgeOut, VerifierOut, CaseLawCite


class _Pub:
    def __init__(self): self.events = []
    async def publish(self, jid, e): self.events.append(e)


def _async_seq(start: int = 0):
    counter = {"n": start}

    async def factory() -> int:
        counter["n"] += 1
        return counter["n"]

    return factory


@pytest.mark.asyncio
async def test_compare_cell_happy_path(monkeypatch):
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    sem = asyncio.Semaphore(2)

    async def fake_a(**kw):
        return AnalyzerAOut(standard_ref="§6", standard_quote="x", diff="누락", rationale="r")
    async def fake_b(**kw):
        return AnalyzerBOut(sample_size=100, sample_match_pct=20.0, cited_cases=[], rationale="r")
    async def fake_judge(**kw):
        return JudgeOut(consensus="agree", severity="amber", summary="s", recommendation="r")
    async def fake_verifier(**kw):
        return VerifierOut(verdict="pass", flags=[], rewritten=None)

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_judge", fake_judge)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_verifier", fake_verifier)

    cell = {"id": "c1", "clause_text": "...", "dimension_keys": []}
    context = {"standards": [], "stats": [], "precedents": [], "law_index": None, "case_no_set": set()}

    result = await compare_cell_multi(
        cell=cell, context=context, broadcaster=bc, cell_sem=sem, llm_call=lambda m, t: None,
    )
    assert result is not None
    assert result["severity"] == "amber"


@pytest.mark.asyncio
async def test_compare_cell_fails_if_analyzer_a_raises(monkeypatch):
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    sem = asyncio.Semaphore(2)

    async def fake_a(**kw): raise RuntimeError("a fail")
    async def fake_b(**kw):
        return AnalyzerBOut(sample_size=100, sample_match_pct=20.0, cited_cases=[], rationale="r")

    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_a", fake_a)
    monkeypatch.setattr("app.services.multiagent.orchestrator.run_agent_b", fake_b)

    cell = {"id": "c1", "clause_text": "...", "dimension_keys": []}
    context = {"standards": [], "stats": [], "precedents": [], "law_index": None, "case_no_set": set()}

    result = await compare_cell_multi(
        cell=cell, context=context, broadcaster=bc, cell_sem=sem, llm_call=lambda m, t: None,
    )
    assert result is None
