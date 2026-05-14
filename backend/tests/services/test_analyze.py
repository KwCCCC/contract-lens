from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import pytest

from app.services.analyze import AnalysisResult, analyze_to_clean_report
from app.services.classify import NoClausesError
from app.services.retrieval import ChromaCollections
from app.services.retrieval.bm25_index import Bm25Indexes
from app.upstage.chat import ChatResponse
from app.upstage.extract import ExtractedFields
from app.upstage.parse import Page, ParsedDocument

_FILENAME = "내 근로계약서.pdf"


def _doc(paragraphs: list[str]) -> ParsedDocument:
    return ParsedDocument(
        pages=[Page(paragraphs=[{"text": p} for p in paragraphs])],
        has_table=False,
        has_stamp=False,
        has_handwriting=False,
        raw={},
    )


def _classify_response(payload: dict[str, Any]) -> ChatResponse:
    return ChatResponse(content=json.dumps(payload), usage={}, raw=payload)


def _compare_payload(severity: str = "amber") -> dict[str, Any]:
    return {
        "comparable": True,
        "severity": severity,
        "summary": "표준 미달",
        "commentary": "변호사 상담을 권합니다.",
        "comparisons": {
            "standard": {"relevant": False, "reason": "미가용"},
            "precedent": {"relevant": False, "reason": "미가용"},
            "stat": {"relevant": False, "reason": "미가용"},
        },
        "highlights": [],
    }


class _FakeChromaCollection:
    def __init__(self) -> None:
        self.queries: list[Any] = []

    def query(self, **kwargs: Any) -> dict[str, Any]:
        self.queries.append(kwargs)
        return {"ids": [[]], "metadatas": [[]], "documents": [[]]}


def _empty_chroma() -> ChromaCollections:
    return ChromaCollections(
        standards=_FakeChromaCollection(),
        precedents=_FakeChromaCollection(),
        stats=_FakeChromaCollection(),
    )


def _empty_bm25() -> Bm25Indexes:
    return Bm25Indexes()


def _patch_pipeline_two_clauses(
    monkeypatch: pytest.MonkeyPatch,
    *,
    paragraphs: list[str] | None = None,
    extract_fields: dict[str, Any] | None = None,
) -> dict[str, AsyncMock]:
    """parse → 2 paragraph, extract → fields, chat call: 1st = classify_dimensions,
    2nd~ = compare_card (per card 1 chat).
    """
    parse_mock = AsyncMock(
        return_value=_doc(paragraphs or ["김민수 월 200만원", "해고 30일 예고"])
    )
    extract_mock = AsyncMock(
        return_value=ExtractedFields(fields=extract_fields or {}, raw={})
    )
    embed_mock = AsyncMock(return_value=[[0.1] * 8, [0.2] * 8])

    classify_payload = {
        "clauses": [
            {"id": "c-1-1", "dimension_keys_raw": ["wage_weekly_rest"]},
            {"id": "c-1-2", "dimension_keys_raw": ["dismissal"]},
        ]
    }

    chat_responses: list[ChatResponse] = [
        _classify_response(classify_payload),
        _classify_response(_compare_payload("amber")),
        _classify_response(_compare_payload("green")),
    ]
    chat_mock = AsyncMock(side_effect=chat_responses)

    monkeypatch.setattr("app.services.analyze.parse", parse_mock)
    monkeypatch.setattr("app.services.analyze.extract", extract_mock)
    monkeypatch.setattr("app.services.retrieval.embed_batch", embed_mock)
    monkeypatch.setattr("app.services.classify.chat", chat_mock)
    monkeypatch.setattr("app.services.comparison.chat", chat_mock)
    return {
        "parse": parse_mock,
        "extract": extract_mock,
        "embed": embed_mock,
        "chat": chat_mock,
    }


def _patch_pipeline_no_clauses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.services.analyze.parse",
        AsyncMock(return_value=_doc([])),
    )
    monkeypatch.setattr(
        "app.services.analyze.extract",
        AsyncMock(return_value=ExtractedFields(fields={}, raw={})),
    )


async def test_analyze_returns_result_with_parties_mapping(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pdf = tmp_path / "ok.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    _patch_pipeline_two_clauses(
        monkeypatch, extract_fields={"employer_name": "김민수"}
    )

    result = await analyze_to_clean_report(
        pdf, _empty_bm25(), _empty_chroma(), original_filename=_FILENAME
    )
    assert isinstance(result, AnalysisResult)
    # 김민수 = extract whitelist 로 NAME 마스킹된다
    assert any(v == "김민수" for v in result.parties.values())
    assert all(k.startswith("<") and k.endswith(">") for k in result.parties)


async def test_analyze_injects_original_filename(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pdf = tmp_path / "ok.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    _patch_pipeline_two_clauses(monkeypatch)

    result = await analyze_to_clean_report(
        pdf, _empty_bm25(), _empty_chroma(), original_filename=_FILENAME
    )
    assert result.report.original_filename == _FILENAME


async def test_analyze_no_clauses_raises(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pdf = tmp_path / "blank.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    _patch_pipeline_no_clauses(monkeypatch)

    with pytest.raises(NoClausesError):
        await analyze_to_clean_report(
            pdf, _empty_bm25(), _empty_chroma(), original_filename=_FILENAME
        )


async def test_analyze_calls_parse_and_extract(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pdf = tmp_path / "ok.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    mocks = _patch_pipeline_two_clauses(monkeypatch)

    await analyze_to_clean_report(
        pdf, _empty_bm25(), _empty_chroma(), original_filename=_FILENAME
    )
    assert mocks["parse"].await_count == 1
    assert mocks["extract"].await_count == 1
    # extract 는 고정 스키마를 내부에서 쓰므로 file_path 외 인자가 없다
    assert mocks["extract"].call_args.args[1:] == ()
    assert mocks["extract"].call_args.kwargs == {}


async def test_analyze_passes_masked_text_to_classify_dimensions(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pdf = tmp_path / "ok.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    mocks = _patch_pipeline_two_clauses(
        monkeypatch, extract_fields={"employer_name": "김민수"}
    )

    await analyze_to_clean_report(
        pdf, _empty_bm25(), _empty_chroma(), original_filename=_FILENAME
    )
    classify_call = mocks["chat"].call_args_list[0]
    user_msg = next(
        m for m in classify_call.kwargs["messages"] if m["role"] == "user"
    )["content"]
    # 원본 "김민수" 가 placeholder 로 치환되어 있어야 함
    assert "김민수" not in user_msg
    assert "<NAME_" in user_msg


async def test_analyze_extract_names_feed_pii_whitelist(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """extract 의 employer/employee_name 은 PII whitelist 로 마스킹된다."""
    pdf = tmp_path / "ok.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    # "탄지로" 는 extract 가 뽑은 당사자명 — whitelist 가 유일한 NAME 경로.
    mocks = _patch_pipeline_two_clauses(
        monkeypatch,
        paragraphs=["탄지로 대표와 체결한다", "해고 30일 예고"],
        extract_fields={"employer_name": "탄지로", "employee_name": "김민수"},
    )

    result = await analyze_to_clean_report(
        pdf, _empty_bm25(), _empty_chroma(), original_filename=_FILENAME
    )
    assert "탄지로" in result.parties.values()
    classify_call = mocks["chat"].call_args_list[0]
    user_msg = next(
        m for m in classify_call.kwargs["messages"] if m["role"] == "user"
    )["content"]
    assert "탄지로" not in user_msg
