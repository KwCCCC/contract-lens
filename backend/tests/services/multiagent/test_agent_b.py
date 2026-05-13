import pytest
from app.services.multiagent.agent_b import run_agent_b
from app.services.multiagent.schemas import AnalyzerBOut
from app.services.multiagent.sse import MultiAgentBroadcaster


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
async def test_run_agent_b_basic():
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    responses = iter([
        {"type": "tool", "name": "lookup_statistics", "args": {"query": "한도 미기재"}},
        {"type": "tool", "name": "lookup_case_law", "args": {"query": "한도"}},
        {"type": "tool", "name": "lookup_case_law", "args": {"query": "한도"}},
        {"type": "tool", "name": "lookup_case_by_id", "args": {"case_no": "2024나2013287"}},
        {"type": "tool", "name": "lookup_case_by_id", "args": {"case_no": "2024나2013287"}},
        {"type": "terminal", "name": "submit_analyzer_b", "args": {
            "sample_size": 124, "sample_match_pct": 19.0,
            "cited_cases": [{"case_no": "2024나2013287", "relevance": "한도 다툼"}],
            "rationale": "유사 표본 19%, 판례 1건",
        }},
    ])
    async def llm(messages, tools): return next(responses)

    cell = {"id": "c1", "clause_text": "연장근로 ...", "dimension_keys": ["overtime_premium"]}
    context = {"standards": [], "stats": [{"document_text": "표본 n=124, 미기재 19%"}], "precedents": []}

    out = await run_agent_b(cell=cell, context=context, broadcaster=bc, cell_id="c1", llm_call=llm)
    assert isinstance(out, AnalyzerBOut)
    assert out.sample_size == 124
