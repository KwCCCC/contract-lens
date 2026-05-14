from collections.abc import Awaitable, Callable, Sequence
from typing import Any
from unittest.mock import MagicMock

import pytest

from app.services.multiagent.agent_a import run_agent_a
from app.services.multiagent.schemas import AnalyzerAOut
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
async def test_agent_a_uses_chroma_for_standard_lookup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_embed(texts: Sequence[str]) -> list[list[float]]:
        return [[0.1] * 8 for _ in texts]
    monkeypatch.setattr("app.services.multiagent.collection_query.embed_batch", fake_embed)

    standards_col = MagicMock()
    standards_col.query.return_value = {
        "documents": [["표준계약서 §6 ② 연장근로는 1주 12시간 한도..."]],
        "metadatas": [[{"id": "std_53", "dimension_key": "overtime_premium"}]],
        "distances": [[0.1]],
    }
    chroma = MagicMock()
    chroma.standards = standards_col
    chroma.precedents = MagicMock()
    chroma.stats = MagicMock()

    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j1", seq_factory=_async_seq())

    from tests.services.multiagent.conftest import scripted_llm

    llm = scripted_llm([
        ("lookup_standard_clause", {"query": "연장근로 한도"}),
        ("submit_analyzer_a", {
            "standard_ref": "§6 ②", "standard_quote": "1주 12시간 한도",
            "diff": "한도 누락", "rationale": "표준 명시. 본 조항 누락.",
        }),
    ])

    cell = {"id": "c1", "clause_text": "연장근로 ...", "dimension_keys": ["overtime_premium"]}
    context: dict[str, list[Any]] = {"standards": [], "stats": [], "precedents": []}

    out = await run_agent_a(cell=cell, context=context, broadcaster=bc, cell_id="c1",
                            llm_call=llm, chroma=chroma)
    assert isinstance(out, AnalyzerAOut)
    assert standards_col.query.called, "chroma.standards.query 가 호출되어야 함"


@pytest.mark.asyncio
async def test_agent_a_falls_back_to_seed_when_chroma_none() -> None:
    bc = MultiAgentBroadcaster(publisher=_Pub(), job_id="j2", seq_factory=_async_seq())

    from tests.services.multiagent.conftest import scripted_llm

    llm = scripted_llm([
        ("lookup_standard_clause", {"query": "임금"}),
        ("submit_analyzer_a", {
            "standard_ref": "§3", "standard_quote": "seed text",
            "diff": "없음", "rationale": "동일",
        }),
    ])

    cell = {"id": "c2", "clause_text": "임금 ...", "dimension_keys": ["wage_weekly_rest"]}
    context: dict[str, list[Any]] = {"standards": [{"document_text": "seed text"}], "stats": [], "precedents": []}

    out = await run_agent_a(cell=cell, context=context, broadcaster=bc, cell_id="c2",
                            llm_call=llm, chroma=None)
    assert isinstance(out, AnalyzerAOut)
