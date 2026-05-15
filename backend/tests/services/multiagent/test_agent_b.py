from collections.abc import Awaitable, Callable
from typing import Any

import pytest

from app.services.multiagent.agent_b import run_agent_b
from app.services.multiagent.schemas import AnalyzerBOut
from app.services.multiagent.sse import MultiAgentBroadcaster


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
async def test_run_agent_b_basic() -> None:
    from tests.services.multiagent.conftest import scripted_llm

    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())
    llm = scripted_llm([
        ("lookup_statistics", {"query": "한도 미기재"}),
        ("lookup_case_law", {"query": "한도"}),
        ("lookup_case_law", {"query": "한도"}),
        ("lookup_case_by_id", {"case_no": "2024나2013287"}),
        ("lookup_case_by_id", {"case_no": "2024나2013287"}),
        ("submit_analyzer_b", {
            "sample_size": 124, "sample_match_pct": 19.0,
            "cited_cases": [{"case_no": "2024나2013287", "relevance": "한도 다툼"}],
            "stat_rationale": "유사 표본 19%, 한도 미기재 비율",
            "precedent_rationale": "판례 2024나2013287: 한도 다툼 확인",
        }),
    ])

    cell = {"id": "c1", "clause_text": "연장근로 ...", "dimension_keys": ["overtime_premium"]}
    context = {"standards": [], "stats": [{"document_text": "표본 n=124, 미기재 19%"}], "precedents": []}

    out = await run_agent_b(cell=cell, context=context, broadcaster=bc, cell_id="c1", llm_call=llm)
    assert isinstance(out, AnalyzerBOut)
    assert out.sample_size == 124
