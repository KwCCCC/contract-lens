from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.api.schemas.report import ReportResponse
from app.models.job import Job, JobStatus
from app.pii.walker import restore_for_live

_LIVE_RESTORE_TTL = timedelta(minutes=30)


def restore_report_for_live(report: ReportResponse, parties: dict[str, str]) -> ReportResponse:
    restored_dict = restore_for_live(report.model_dump(mode="json"), parties)
    return ReportResponse.model_validate(restored_dict)


def is_expired_for_live(job: Job) -> bool:
    if job.status != JobStatus.DONE:
        return True
    if job.completed_at is None:
        return True
    age = datetime.now(UTC) - _to_utc(job.completed_at)
    return age > _LIVE_RESTORE_TTL


def _to_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value
