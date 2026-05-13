from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.models.job import Job, JobStage, JobStatus
from app.services.pipeline import (
    SessionFactory,
    _bump_seq,
    _enter_stage,
    _fail_stage,
    _mark_cancelled,
    _transition_running,
)
from app.sse.events import StageEvent
from app.sse.pubsub import SsePublisher


@pytest.fixture
def session_factory(tmp_path: Path) -> SessionFactory:
    engine = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(engine)

    def _factory() -> Session:
        return Session(engine)

    return _factory


def _insert_job(
    factory: SessionFactory,
    *,
    status: JobStatus = JobStatus.QUEUED,
    stage: JobStage = JobStage.QUEUED,
) -> str:
    with factory() as session:
        job = Job(sha256="a" * 64, status=status, current_stage=stage)
        session.add(job)
        session.commit()
        session.refresh(job)
        return job.id


def _reload(factory: SessionFactory, job_id: str) -> Job:
    with factory() as session:
        job = session.get(Job, job_id)
        assert job is not None
        return job


async def test_transition_running_from_queued(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory)
    await _transition_running(session_factory, job_id)
    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.RUNNING
    assert job.started_at is not None


async def test_transition_running_rowcount_zero_raises(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.DONE)
    with pytest.raises(RuntimeError, match="queued state lost"):
        await _transition_running(session_factory, job_id)


async def test_enter_stage_bumps_seq_and_publishes(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    publisher = SsePublisher()
    queue = await publisher.subscribe(job_id)

    await _enter_stage(session_factory, publisher, job_id, JobStage.PARSING)

    job = _reload(session_factory, job_id)
    assert job.current_stage == JobStage.PARSING
    assert job.last_event_seq == 1

    event = await asyncio.wait_for(queue.get(), timeout=0.5)
    assert isinstance(event, StageEvent)
    assert event.stage == JobStage.PARSING
    assert event.seq == 1
    assert event.stage_label  # non-empty


async def test_bump_seq_returns_incremented(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    assert await _bump_seq(session_factory, job_id) == 1
    assert await _bump_seq(session_factory, job_id) == 2


async def test_mark_cancelled_running_returns_1(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.RUNNING)
    rc = await _mark_cancelled(session_factory, job_id)
    assert rc == 1
    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.CANCELLED
    assert job.last_error_type == "cancelled"
    assert job.completed_at is not None


async def test_mark_cancelled_queued_returns_1(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.QUEUED)
    rc = await _mark_cancelled(session_factory, job_id)
    assert rc == 1


async def test_mark_cancelled_after_done_returns_0(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.DONE)
    rc = await _mark_cancelled(session_factory, job_id)
    assert rc == 0
    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.DONE


async def test_fail_stage_uses_last_error_alias(session_factory: SessionFactory) -> None:
    job_id = _insert_job(
        session_factory, status=JobStatus.RUNNING, stage=JobStage.PARSING
    )
    await _fail_stage(
        session_factory, job_id, error_code="analysis_no_clauses", error_message="0건"
    )
    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.FAILED
    assert job.last_error_type == "analysis_no_clauses"
    assert job.last_error_detail == "0건"
    assert job.completed_at is not None
    assert job.current_stage == JobStage.PARSING


async def test_fail_stage_ignores_non_running(session_factory: SessionFactory) -> None:
    job_id = _insert_job(session_factory, status=JobStatus.QUEUED)
    await _fail_stage(session_factory, job_id, error_code="x", error_message="y")
    job = _reload(session_factory, job_id)
    assert job.status == JobStatus.QUEUED


def test_job_stage_does_not_have_error_member() -> None:
    member_names = {m.name for m in JobStage}
    assert "ERROR" not in member_names
