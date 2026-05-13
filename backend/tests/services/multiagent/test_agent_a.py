import pytest

from app.services.multiagent.agent_a import run_agent_a
from app.services.multiagent.schemas import AnalyzerAOut


@pytest.mark.asyncio
async def test_run_agent_a_with_mocked_llm():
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

    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())

    responses = iter([
        {"type": "tool", "name": "lookup_standard_clause", "args": {"query": "연장근로"}},
        {"type": "tool", "name": "lookup_standard_section", "args": {"section_id": "§6"}},
        {"type": "tool", "name": "lookup_standard_section", "args": {"section_id": "§6"}},
        {"type": "terminal", "name": "submit_analyzer_a", "args": {
            "standard_ref": "표준 §6 ②",
            "standard_quote": "1주 12시간 한도",
            "diff": "한도 누락",
            "rationale": "표준은 한도 명시. 본 조항 누락.",
        }},
    ])

    async def llm(messages, tools):
        return next(responses)

    cell = {"id": "c1", "clause_text": "연장근로 ...", "dimension_keys": ["overtime_premium"]}
    context = {"standards": [{"document_text": "표준 §6 ② ..."}], "stats": [], "precedents": []}

    out = await run_agent_a(cell=cell, context=context, broadcaster=bc, cell_id="c1", llm_call=llm)
    assert isinstance(out, AnalyzerAOut)
    assert out.standard_ref == "표준 §6 ②"
