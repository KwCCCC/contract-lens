from collections.abc import Awaitable, Callable, Sequence
from typing import Any
from unittest.mock import MagicMock

import pytest

from app.services.multiagent.agent_b import run_agent_b
from app.services.multiagent.schemas import AnalyzerBOut
from app.services.multiagent.sse import MultiAgentBroadcaster


def _async_seq() -> Callable[[], Awaitable[int]]:
    n = {"v": 0}

    async def factory() -> int:
        n["v"] += 1
        return n["v"]

    return factory


class _Pub:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def publish(self, jid: str, e: Any) -> None:
        self.events.append(e)


@pytest.mark.asyncio
async def test_agent_b_uses_chroma_for_precedents(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_embed(texts: Sequence[str]) -> list[list[float]]:
        return [[0.1] * 8 for _ in texts]
    monkeypatch.setattr("app.services.multiagent.collection_query.embed_batch", fake_embed)

    precedents_col = MagicMock()
    precedents_col.query.return_value = {
        "documents": [["연장근로 한도 위반 사건 판결문..."]],
        "metadatas": [[{"case_no": "2024나2013287", "dimension_key": "overtime_premium"}]],
        "distances": [[0.15]],
    }
    chroma = MagicMock()
    chroma.standards = MagicMock()
    chroma.precedents = precedents_col
    chroma.stats = MagicMock()
    chroma.stats.query.return_value = {
        "documents": [["표본 n=100, 미기재 20%"]],
        "metadatas": [[{"dimension_key": "overtime_premium"}]],
        "distances": [[0.2]],
    }

    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())

    from tests.services.multiagent.conftest import scripted_llm

    llm = scripted_llm([
        ("lookup_statistics", {"query": "연장근로 미기재"}),
        ("lookup_statistics", {"query": "연장근로 미기재"}),
        ("lookup_statistics", {"query": "연장근로 미기재"}),
        ("lookup_case_law", {"query": "연장근로 한도"}),
        ("submit_analyzer_b", {
            "sample_size": 100, "sample_match_pct": 20.0,
            "cited_cases": [{"case_no": "2024나2013287", "relevance": "한도 다툼"}],
            "stat_rationale": "표본 n=100, 미기재 20%",
            "precedent_rationale": "판례 2024나2013287: 한도 다툼 확인",
        }),
    ])

    cell = {"id": "c1", "clause_text": "연장근로 ...", "dimension_keys": ["overtime_premium"]}
    context: dict[str, list[Any]] = {"standards": [], "stats": [], "precedents": []}

    out = await run_agent_b(cell=cell, context=context, broadcaster=bc, cell_id="c1",
                            llm_call=llm, chroma=chroma)
    assert isinstance(out, AnalyzerBOut)
    assert precedents_col.query.called, "chroma.precedents.query 가 호출되어야 함"


@pytest.mark.asyncio
async def test_agent_b_case_no_matching_via_chroma(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_embed(texts: Sequence[str]) -> list[list[float]]:
        return [[0.1] * 8 for _ in texts]
    monkeypatch.setattr("app.services.multiagent.collection_query.embed_batch", fake_embed)

    precedents_col = MagicMock()
    precedents_col.query.return_value = {
        "documents": [["[2024나999] 임금 지급 지연 판결"]],
        "metadatas": [[{"case_no": "2024나999"}]],
        "distances": [[0.05]],
    }
    chroma = MagicMock()
    chroma.precedents = precedents_col
    chroma.stats = MagicMock()
    chroma.stats.query.return_value = {"documents": [[]], "metadatas": [[]], "distances": [[]]}

    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j2", seq_factory=_async_seq())

    from tests.services.multiagent.conftest import scripted_llm

    llm = scripted_llm([
        ("lookup_statistics", {"query": "임금 지연"}),
        ("lookup_statistics", {"query": "임금 지연"}),
        ("lookup_statistics", {"query": "임금 지연"}),
        ("lookup_case_by_id", {"case_no": "2024나999"}),
        ("submit_analyzer_b", {
            "sample_size": 50, "sample_match_pct": 10.0,
            "cited_cases": [{"case_no": "2024나999", "relevance": "임금 지연"}],
            "stat_rationale": "표본 n=50, 임금 지연 10%",
            "precedent_rationale": "판례 2024나999: 임금 지연 확인",
        }),
    ])

    cell = {"id": "c2", "clause_text": "임금 지연 ...", "dimension_keys": ["wage_weekly_rest"]}
    context: dict[str, list[Any]] = {"standards": [], "stats": [], "precedents": []}

    out = await run_agent_b(cell=cell, context=context, broadcaster=bc, cell_id="c2",
                            llm_call=llm, chroma=chroma)
    assert isinstance(out, AnalyzerBOut)
    assert precedents_col.query.called, "lookup_case_by_id fallback 시 chroma.precedents.query 호출"
