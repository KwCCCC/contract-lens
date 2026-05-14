from __future__ import annotations

from typing import Any

import pytest


async def _noop_llm(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return {"content": None, "tool_calls": []}


@pytest.mark.asyncio
async def test_run_comparing_multi_iterates_cells_with_sem(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services.multiagent.runner import run_comparing_multi
    from app.services.retrieval import RetrievedHits

    cells = [{"id": f"c{i}", "clause_text": "x", "dimension_keys": []} for i in range(3)]
    retrieved = [RetrievedHits(standard=None, precedent=None, stat=None) for _ in cells]

    call_log: list[str] = []

    async def fake_compare(
        *,
        cell: Any,
        context: Any,
        broadcaster: Any,
        cell_sem: Any,
        llm_call: Any,
    ) -> dict[str, Any]:
        call_log.append(cell["id"])
        return {"severity": "amber", "summary": "x", "comparisons": {}, "highlights": []}

    monkeypatch.setattr("app.services.multiagent.runner.compare_cell_multi", fake_compare)

    class _BC:
        pass

    results = await run_comparing_multi(
        cells=cells,
        retrieved=retrieved,
        law_index=None,
        case_no_set=frozenset(),
        broadcaster=_BC(),  # type: ignore[arg-type]
        llm_call=_noop_llm,
        cell_inflight_cap=2,
    )
    assert len(results) == 3
    assert sorted(call_log) == ["c0", "c1", "c2"]


@pytest.mark.asyncio
async def test_run_comparing_multi_invokes_compare_item_hooks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services.classify import ClassifiedClause, ExtractedClause
    from app.services.multiagent.runner import run_comparing_multi
    from app.services.retrieval import RetrievedHits

    cells = [{"id": f"c{i}", "clause_text": "x", "dimension_keys": []} for i in range(2)]
    retrieved = [RetrievedHits(standard=None, precedent=None, stat=None) for _ in cells]
    cards = [
        ClassifiedClause(
            clause=ExtractedClause(
                id=f"c{i}", clause_text="조항 본문", clause_order=i + 1, page=1
            ),
            dimension_keys=[],
        )
        for i in range(2)
    ]

    async def fake_compare(
        *,
        cell: Any,
        context: Any,
        broadcaster: Any,
        cell_sem: Any,
        llm_call: Any,
    ) -> dict[str, Any]:
        return {"severity": "amber", "summary": "x", "comparisons": {}, "highlights": []}

    monkeypatch.setattr("app.services.multiagent.runner.compare_cell_multi", fake_compare)

    starts: list[str] = []
    dones: list[tuple[str, int, int]] = []

    async def _on_start(card: ClassifiedClause) -> None:
        starts.append(card.clause.id)

    async def _on_done(card: ClassifiedClause, done: int, total: int) -> None:
        dones.append((card.clause.id, done, total))

    await run_comparing_multi(
        cells=cells,
        cards=cards,
        retrieved=retrieved,
        law_index=None,
        case_no_set=frozenset(),
        broadcaster=object(),  # type: ignore[arg-type]
        llm_call=_noop_llm,
        cell_inflight_cap=2,
        on_compare_item_start=_on_start,
        on_compare_item_done=_on_done,
    )

    assert sorted(starts) == ["c0", "c1"]
    assert sorted(d[0] for d in dones) == ["c0", "c1"]
    assert sorted(d[1] for d in dones) == [1, 2]
    assert all(d[2] == 2 for d in dones)


@pytest.mark.asyncio
async def test_run_comparing_multi_length_mismatch_raises() -> None:
    from app.services.multiagent.runner import run_comparing_multi
    from app.services.retrieval import RetrievedHits

    cells = [{"id": "c0", "clause_text": "x", "dimension_keys": []}]
    retrieved = [
        RetrievedHits(standard=None, precedent=None, stat=None),
        RetrievedHits(standard=None, precedent=None, stat=None),
    ]

    with pytest.raises(ValueError, match="mismatch"):
        await run_comparing_multi(
            cells=cells,
            retrieved=retrieved,
            law_index=None,
            case_no_set=frozenset(),
            broadcaster=None,  # type: ignore[arg-type]
            llm_call=_noop_llm,
            cell_inflight_cap=2,
        )


@pytest.mark.asyncio
async def test_analyze_to_clean_report_uses_legacy_when_no_broadcaster(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """broadcaster=None 이면 기존 run_comparing 경로로 동작해야 한다."""
    from pathlib import Path
    from unittest.mock import AsyncMock

    from app.services.analyze import analyze_to_clean_report
    from app.services.retrieval import ChromaCollections
    from app.services.retrieval.bm25_index import Bm25Indexes
    from app.upstage.extract import ExtractedFields
    from app.upstage.parse import Page, ParsedDocument

    called = {"legacy": False, "multi": False}

    def _doc(paragraphs: list[str]) -> ParsedDocument:
        return ParsedDocument(
            pages=[Page(paragraphs=[{"text": p} for p in paragraphs])],
            has_table=False, has_stamp=False, has_handwriting=False, raw={},
        )

    import json

    from app.upstage.chat import ChatResponse

    def _chat_resp(payload: dict[str, Any]) -> ChatResponse:
        return ChatResponse(content=json.dumps(payload), usage={}, raw=payload)

    classify_payload: dict[str, Any] = {
        "clauses": [{"id": "c-1-1", "dimension_keys_raw": ["wage_weekly_rest"]}]
    }
    compare_payload: dict[str, Any] = {
        "comparable": True, "severity": "green", "summary": "ok", "commentary": "ok",
        "comparisons": {
            "standard": {"relevant": False},
            "precedent": {"relevant": False},
            "stat": {"relevant": False},
        },
        "highlights": [],
    }

    monkeypatch.setattr("app.services.analyze.parse", AsyncMock(return_value=_doc(["김민수 월 200만원"])))
    monkeypatch.setattr("app.services.analyze.extract", AsyncMock(return_value=ExtractedFields(fields={}, raw={})))
    monkeypatch.setattr("app.services.retrieval.embed_batch", AsyncMock(return_value=[[0.1] * 8]))
    monkeypatch.setattr("app.services.classify.chat", AsyncMock(return_value=_chat_resp(classify_payload)))
    monkeypatch.setattr("app.services.comparison.chat", AsyncMock(return_value=_chat_resp(compare_payload)))

    async def _fake_run_comparing(
        cards: Any, retrieved: Any, **_kwargs: Any
    ) -> list[Any]:
        called["legacy"] = True
        from app.services.comparison import SolarComparisonOutput
        return [SolarComparisonOutput.model_validate(compare_payload) for _ in cards]

    monkeypatch.setattr("app.services.analyze.run_comparing", _fake_run_comparing)

    class _FakeChroma:
        def query(self, **kwargs: Any) -> dict[str, Any]:
            return {"ids": [[]], "metadatas": [[]], "documents": [[]]}

    chroma = ChromaCollections(
        standards=_FakeChroma(), precedents=_FakeChroma(), stats=_FakeChroma()
    )
    bm25 = Bm25Indexes()

    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(b"%PDF-1.4 fake")
        pdf_path = Path(f.name)

    result = await analyze_to_clean_report(
        pdf_path, bm25, chroma, original_filename="contract.pdf", broadcaster=None
    )
    assert called["legacy"] is True
    assert result.report is not None
