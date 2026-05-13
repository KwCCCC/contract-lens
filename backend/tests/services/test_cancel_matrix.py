from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.models.job import Job, JobStage, JobStatus
from app.services.pipeline import CancelResult, cancel_job
from app.services.task_manager import TaskManager


@pytest.fixture
def session_factory(tmp_path: Path) -> Callable[[], Session]:
    engine = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(engine)

    def _factory() -> Session:
        return Session(engine)

    return _factory


def _insert_job(
    factory: Callable[[], Session], *, status: JobStatus, stage: JobStage = JobStage.QUEUED
) -> str:
    with factory() as session:
        job = Job(sha256="a" * 64, status=status, current_stage=stage)
        session.add(job)
        session.commit()
        session.refresh(job)
        return job.id


def _reload(factory: Callable[[], Session], job_id: str) -> Job:
    with factory() as session:
        job = session.get(Job, job_id)
        assert job is not None
        return job


async def test_unknown_job_returns_not_found(
    session_factory: Callable[[], Session],
) -> None:
    tm = TaskManager()
    result = await cancel_job(session_factory, tm, "no-such-id")
    assert result == CancelResult(status="not_found")


async def test_queued_job_cancels(session_factory: Callable[[], Session]) -> None:
    jid = _insert_job(session_factory, status=JobStatus.QUEUED)
    tm = TaskManager()
    result = await cancel_job(session_factory, tm, jid)
    assert result.status == "cancelled"
    job = _reload(session_factory, jid)
    assert job.status == JobStatus.CANCELLED


async def test_running_job_cancels_task(session_factory: Callable[[], Session]) -> None:
    jid = _insert_job(
        session_factory, status=JobStatus.RUNNING, stage=JobStage.PARSING
    )
    tm = TaskManager()

    async def _long() -> None:
        await asyncio.sleep(10)

    task = tm.register(jid, _long())
    result = await cancel_job(session_factory, tm, jid)
    assert result.status == "cancelled"
    with pytest.raises(asyncio.CancelledError):
        await task
    job = _reload(session_factory, jid)
    assert job.status == JobStatus.CANCELLED


async def test_done_job_returns_conflict(
    session_factory: Callable[[], Session],
) -> None:
    jid = _insert_job(session_factory, status=JobStatus.DONE, stage=JobStage.DONE)
    tm = TaskManager()
    result = await cancel_job(session_factory, tm, jid)
    assert result.status == "conflict"
    job = _reload(session_factory, jid)
    assert job.status == JobStatus.DONE


async def test_failed_job_returns_conflict(
    session_factory: Callable[[], Session],
) -> None:
    jid = _insert_job(session_factory, status=JobStatus.FAILED)
    tm = TaskManager()
    result = await cancel_job(session_factory, tm, jid)
    assert result.status == "conflict"


async def test_cancelled_job_returns_conflict(
    session_factory: Callable[[], Session],
) -> None:
    jid = _insert_job(session_factory, status=JobStatus.CANCELLED)
    tm = TaskManager()
    result = await cancel_job(session_factory, tm, jid)
    assert result.status == "conflict"
