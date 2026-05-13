from __future__ import annotations

from datetime import UTC, datetime

from pydantic import TypeAdapter

from app.api.schemas.report import (
    ClauseCard,
    ClauseMetadata,
    Comparisons,
    Paragraph,
    PrecedentCell,
    ReportResponse,
    RiskSummary,
    StandardCell,
    StatCell,
)
from app.models.job import JobStage
from app.sse.events import (
    CancelledEvent,
    DoneEvent,
    ErrorEvent,
    ProgressEvent,
    SseEvent,
    StageEvent,
)

adapter: TypeAdapter[
    StageEvent | ProgressEvent | DoneEvent | ErrorEvent | CancelledEvent
] = TypeAdapter(SseEvent)


def _empty_report() -> ReportResponse:
    return ReportResponse(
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
        clauses=[
            ClauseCard(
                id="c-1",
                clause_order=1,
                page=1,
                dimension_keys=["wage_weekly_rest"],
                severity="green",
                summary="요약",
                source_text="원문",
                paragraphs=[Paragraph(text="원문", marks=[])],
                commentary_text="해설",
                comparisons=Comparisons(
                    standard=StandardCell(relevant=False),
                    precedent=PrecedentCell(relevant=False),
                    stat=StatCell(relevant=False),
                ),
                metadata=ClauseMetadata(),
            )
        ],
    )


def test_stage_event_roundtrip() -> None:
    e = StageEvent(
        type="stage",
        seq=1,
        stage=JobStage.PARSING,
        stage_label="표·조항 구조 인식 중",
        started_at=datetime(2026, 5, 13, 12, 0, 0, tzinfo=UTC),
    )
    parsed = adapter.validate_python(e.model_dump())
    assert isinstance(parsed, StageEvent)
    assert parsed.stage == JobStage.PARSING


def test_progress_event() -> None:
    e = ProgressEvent(
        type="progress",
        seq=2,
        stage=JobStage.RETRIEVING,
        item_id="card-1",
        item_status="running",
    )
    parsed = adapter.validate_python(e.model_dump())
    assert isinstance(parsed, ProgressEvent)
    assert parsed.item_status == "running"


def test_done_event_has_report() -> None:
    e = DoneEvent(
        type="done",
        seq=99,
        job_id="j-1",
        report_id="r-1",
        report=_empty_report(),
    )
    parsed = adapter.validate_python(e.model_dump())
    assert isinstance(parsed, DoneEvent)
    assert parsed.report.id == "r-1"


def test_error_event_code_and_message() -> None:
    e = ErrorEvent(
        type="error",
        seq=50,
        code="upstage.quota_exceeded",
        stage=JobStage.PARSING,
        message="할당량을 초과했습니다",
    )
    parsed = adapter.validate_python(e.model_dump())
    assert isinstance(parsed, ErrorEvent)
    assert parsed.code == "upstage.quota_exceeded"


def test_cancelled_event() -> None:
    e = CancelledEvent(type="cancelled", seq=51)
    parsed = adapter.validate_python(e.model_dump())
    assert isinstance(parsed, CancelledEvent)
    assert parsed.seq == 51


def test_discriminator_chooses_correct_subclass() -> None:
    raw = {
        "type": "stage",
        "seq": 1,
        "stage": "classifying",
        "stage_label": "조항 토픽 분류 중",
        "started_at": "2026-05-13T12:00:00+00:00",
    }
    parsed = adapter.validate_python(raw)
    assert isinstance(parsed, StageEvent)
    assert parsed.stage == JobStage.CLASSIFYING
