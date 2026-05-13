from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401  (모델 등록)
from app.models.job import Job, JobStage, JobStatus
from app.observability.error_recorder import record_job_error
from app.upstage.errors import ErrorCode, UpstageQuotaError, UpstageSchemaMismatch


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    db_path = tmp_path / "t.db"
    eng = create_engine(
        f"sqlite:///{db_path}",
        echo=False,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(eng, "connect")
    def _set_pragma(conn: object, _record: object) -> None:
        cursor = conn.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    SQLModel.metadata.create_all(eng)
    try:
        yield eng
    finally:
        eng.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with Session(engine) as s:
        yield s


@pytest.fixture
def seeded_running_job(session: Session) -> dict[str, str]:
    job = Job(status=JobStatus.RUNNING, current_stage=JobStage.PARSING)
    session.add(job)
    session.commit()
    session.refresh(job)
    return {"job_id": job.id}


def test_quota_persists_strenum(
    session: Session, seeded_running_job: dict[str, str]
) -> None:
    job_id = seeded_running_job["job_id"]
    record_job_error(session, job_id, UpstageQuotaError("rate limit"))
    job = session.get(Job, job_id)
    assert job is not None
    assert job.last_error_type == ErrorCode.QUOTA_EXCEEDED.value
    assert job.status == JobStatus.FAILED
    assert "rate limit" not in (job.last_error_type or "")


def test_schema_mismatch(
    session: Session, seeded_running_job: dict[str, str]
) -> None:
    job_id = seeded_running_job["job_id"]
    record_job_error(session, job_id, UpstageSchemaMismatch("missing field"))
    job = session.get(Job, job_id)
    assert job is not None
    assert job.last_error_type == ErrorCode.SCHEMA_MISMATCH.value


def test_unknown_exception_maps_internal(
    session: Session, seeded_running_job: dict[str, str]
) -> None:
    job_id = seeded_running_job["job_id"]
    record_job_error(
        session,
        job_id,
        RuntimeError("internal pii: /Users/foo/secret.pdf"),
    )
    job = session.get(Job, job_id)
    assert job is not None
    assert job.last_error_type == ErrorCode.INTERNAL_ERROR.value
    assert "/Users/foo" not in (job.last_error_type or "")
    assert job.last_error_detail is None


def test_log_exception_invoked(
    caplog: pytest.LogCaptureFixture,
    session: Session,
    seeded_running_job: dict[str, str],
) -> None:
    job_id = seeded_running_job["job_id"]
    with caplog.at_level("ERROR"):
        record_job_error(session, job_id, RuntimeError("boom"))
    assert any(
        "boom" in rec.message or "RuntimeError" in rec.message
        for rec in caplog.records
    )


def test_completed_at_set(
    session: Session, seeded_running_job: dict[str, str]
) -> None:
    job_id = seeded_running_job["job_id"]
    record_job_error(session, job_id, RuntimeError("x"))
    job = session.get(Job, job_id)
    assert job is not None
    assert job.completed_at is not None
