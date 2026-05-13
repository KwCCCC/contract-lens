from __future__ import annotations

from datetime import UTC, datetime, timedelta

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
from app.models.job import Job, JobStage, JobStatus
from app.pii.restore import is_expired_for_live, restore_report_for_live


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _risk() -> RiskSummary:
    return RiskSummary(
        level="low",
        total_clauses=1,
        red_count=0,
        amber_count=0,
        green_count=1,
        score=100,
        lawyer_cta=False,
    )


def _clause(
    *,
    source_text: str = "ok",
    commentary_text: str = "",
    paragraph_text: str = "para",
    standard_diff: str | None = None,
    stat_diff: str | None = None,
) -> ClauseCard:
    return ClauseCard(
        id="c-1",
        clause_order=1,
        page=1,
        dimension_keys=[],
        severity="green",
        summary="",
        source_text=source_text,
        paragraphs=[Paragraph(text=paragraph_text, marks=[])],
        commentary_text=commentary_text,
        comparisons=Comparisons(
            standard=StandardCell(relevant=False, diff_text=standard_diff),
            precedent=PrecedentCell(relevant=False),
            stat=StatCell(relevant=False, diff_text=stat_diff),
        ),
        metadata=ClauseMetadata(),
    )


def _report(clause: ClauseCard | None = None) -> ReportResponse:
    return ReportResponse(
        id="rep-1",
        created_at=_utcnow(),
        contract_type_label="employment",
        risk_summary=_risk(),
        clauses=[clause or _clause()],
    )


def _job(
    *,
    status: JobStatus = JobStatus.DONE,
    completed_at: datetime | None = None,
) -> Job:
    return Job(
        id="j-1",
        sha256="abc",
        status=status,
        current_stage=JobStage.DONE if status == JobStatus.DONE else JobStage.QUEUED,
        completed_at=completed_at,
    )


def test_restore_replaces_placeholder_in_source_text() -> None:
    report = _report(_clause(source_text="<HOST_0> 과 <GUEST_0> 간 계약"))
    restored = restore_report_for_live(
        report, {"<HOST_0>": "홍길동", "<GUEST_0>": "김철수"}
    )
    assert restored.clauses[0].source_text == "홍길동 과 김철수 간 계약"


def test_restore_replaces_placeholder_in_commentary_text() -> None:
    report = _report(_clause(commentary_text="<HOST_0> 가 갑"))
    restored = restore_report_for_live(report, {"<HOST_0>": "홍길동"})
    assert restored.clauses[0].commentary_text == "홍길동 가 갑"


def test_restore_replaces_placeholder_in_paragraph_text() -> None:
    report = _report(_clause(paragraph_text="<HOST_0> 작성"))
    restored = restore_report_for_live(report, {"<HOST_0>": "홍길동"})
    assert restored.clauses[0].paragraphs[0].text == "홍길동 작성"


def test_restore_handles_safe_field_stat_diff_text() -> None:
    report = _report(_clause(stat_diff="평균 임금 <HOST_0> 200만원"))
    restored = restore_report_for_live(report, {"<HOST_0>": "홍길동"})
    assert restored.clauses[0].comparisons.stat.diff_text == "평균 임금 홍길동 200만원"


def test_restore_with_empty_parties_returns_validated_deep_copy() -> None:
    report = _report()
    restored = restore_report_for_live(report, {})
    assert isinstance(restored, ReportResponse)
    assert restored is not report
    assert restored.id == "rep-1"


def test_restore_leaves_unknown_placeholder_intact() -> None:
    report = _report(_clause(source_text="<UNKNOWN_9> 잔존"))
    restored = restore_report_for_live(report, {"<HOST_0>": "홍길동"})
    assert restored.clauses[0].source_text == "<UNKNOWN_9> 잔존"


def test_is_expired_within_30min_false() -> None:
    job = _job(completed_at=_utcnow() - timedelta(minutes=10))
    assert is_expired_for_live(job) is False


def test_is_expired_after_30min_true() -> None:
    job = _job(completed_at=_utcnow() - timedelta(minutes=31))
    assert is_expired_for_live(job) is True


def test_is_expired_non_done_status_true() -> None:
    job = _job(status=JobStatus.CANCELLED, completed_at=None)
    assert is_expired_for_live(job) is True


def test_is_expired_done_without_completed_at_true() -> None:
    job = _job(status=JobStatus.DONE, completed_at=None)
    assert is_expired_for_live(job) is True


def test_parties_is_not_field_on_report_response() -> None:
    report = _report()
    assert "parties" not in ReportResponse.model_fields
    restored = restore_report_for_live(report, {"<HOST_0>": "홍길동"})
    assert "parties" not in type(restored).model_fields
