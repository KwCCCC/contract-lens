from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlmodel import Session

from app.models.job import Job, JobStatus
from app.upstage.errors import ErrorCode, UpstageError

logger = logging.getLogger(__name__)


def exception_to_error_code(exc: BaseException) -> ErrorCode:
    if isinstance(exc, UpstageError):
        return exc.code
    return ErrorCode.INTERNAL_ERROR


def record_job_error(session: Session, job_id: str, exc: BaseException) -> None:
    code = exception_to_error_code(exc)
    job = session.get(Job, job_id)
    if job is not None:
        job.status = JobStatus.FAILED
        job.last_error_type = code.value
        job.last_error_detail = None
        job.completed_at = datetime.now(UTC)
        session.add(job)
        session.commit()
    logger.exception(
        "job %s failed: %s", job_id, type(exc).__name__, exc_info=exc
    )
