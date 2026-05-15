from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import pytest

from app.services.multiagent.agent_judge import run_agent_judge
from app.services.multiagent.law_index import load_law_index
from app.services.multiagent.schemas import AnalyzerAOut, AnalyzerBOut, CaseLawCite, JudgeOut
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
async def test_judge_uses_lookup_law_tool(tmp_path: Path) -> None:
    json_path = tmp_path / "law.json"
    json_path.write_text(
        '[{"article_id":"labor_53","law_name":"근기법","article_number":"§53",'
        '"label":"연장근로","body":"1주 12시간 한도 ...","source_url":"u",'
        '"dimension_keys":["overtime_premium"],"category":"labor_law"}]',
        encoding="utf-8",
    )
    idx = load_law_index(json_path)
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())

    from tests.services.multiagent.conftest import scripted_llm

    llm = scripted_llm([
        ("lookup_law_article", {"article_id": "labor_53"}),
        ("submit_judge", {
            "consensus": "agree", "severity": "amber",
            "summary": "표준 차이 + 실무 19%", "recommendation": "한도 명시 권장",
        }),
    ])

    a_out = AnalyzerAOut(standard_ref="§6 ②", standard_quote="...", diff="누락", rationale="x")
    b_out = AnalyzerBOut(sample_size=124, sample_match_pct=19.0,
                         cited_cases=[CaseLawCite(case_no="2024나1", relevance="다툼")],
                         stat_rationale="표본 19%, 한도 미기재",
                         precedent_rationale="판례 2024나1: 다툼 확인")
    cell = {"id": "c1", "clause_text": "...", "dimension_keys": ["overtime_premium"]}

    out = await run_agent_judge(
        cell=cell, a_out=a_out, b_out=b_out, law_index=idx,
        broadcaster=bc, cell_id="c1", llm_call=llm,
    )
    assert isinstance(out, JudgeOut)
    assert out.severity == "amber"
