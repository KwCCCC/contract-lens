from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.api.schemas.report import (
    ClauseCard,
    ClauseMetadata,
    Comparisons,
    Mark,
    Paragraph,
    PrecedentCell,
    ReportResponse,
    RiskSummary,
    StandardCell,
    StatCell,
)


def _minimal_clause_card() -> ClauseCard:
    return ClauseCard(
        id="c-1",
        clause_order=1,
        page=1,
        dimension_keys=["wage_weekly_rest"],
        severity="green",
        summary="요약",
        source_text="원문",
        paragraphs=[
            Paragraph(
                text="원문",
                marks=[Mark(text_span="원문", severity="green", reason="ok")],
            )
        ],
        commentary_text="해설",
        comparisons=Comparisons(
            standard=StandardCell(relevant=False),
            precedent=PrecedentCell(relevant=False),
            stat=StatCell(relevant=False),
        ),
        metadata=ClauseMetadata(),
    )


def test_report_response_minimal_roundtrip() -> None:
    rr = ReportResponse(
        id="r-1",
        created_at=datetime(2026, 5, 13, 12, 0, 0, tzinfo=UTC),
        contract_type_label="근로계약서",
        risk_summary=RiskSummary(
            level="low",
            total_clauses=1,
            red_count=0,
            amber_count=0,
            green_count=1,
            score=0,
            lawyer_cta=False,
        ),
        clauses=[_minimal_clause_card()],
    )
    dumped = rr.model_dump_json()
    rr2 = ReportResponse.model_validate_json(dumped)
    assert rr2.clauses[0].id == "c-1"


def test_json_schema_dump_callable() -> None:
    schema = ReportResponse.model_json_schema()
    assert "$defs" in schema
    assert "ClauseCard" in schema["$defs"]


def test_risk_summary_level_enum() -> None:
    rs = RiskSummary(
        level="low",
        total_clauses=5,
        red_count=0,
        amber_count=0,
        green_count=5,
        score=0,
        lawyer_cta=False,
    )
    assert rs.level == "low"
    with pytest.raises(ValidationError):
        RiskSummary(
            level="critical",
            total_clauses=1,
            red_count=0,
            amber_count=0,
            green_count=1,
            score=0,
            lawyer_cta=False,
        )


def test_clause_metadata_layout_flags() -> None:
    cm = ClauseMetadata(has_table=True, has_stamp=False, has_handwriting=False)
    assert cm.has_table is True
    assert cm.has_stamp is False
    assert cm.has_handwriting is False


def test_comparison_cells_required() -> None:
    cmp = Comparisons(
        standard=StandardCell(relevant=False),
        precedent=PrecedentCell(relevant=False),
        stat=StatCell(relevant=False),
    )
    assert cmp.standard.relevant is False
    assert cmp.precedent.relevant is False
    assert cmp.stat.relevant is False
    with pytest.raises(ValidationError):
        Comparisons(  # type: ignore[call-arg]
            standard=StandardCell(relevant=False),
            precedent=PrecedentCell(relevant=False),
        )
