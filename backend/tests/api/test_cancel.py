from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlmodel import Session, SQLModel, create_engine

from app.api.exceptions import register_exception_handlers
from app.models.job import Job, JobStage, JobStatus
from app.services.task_manager import TaskManager


def _make_session_factory(tmp_path: Path) -> Callable[[], Session]:
    engine = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(engine)

    def _factory() -> Session:
        return Session(engine)

    return _factory


def _insert_job(
    factory: Callable[[], Session],
    *,
    status: JobStatus,
    stage: JobStage = JobStage.QUEUED,
) -> str:
    with factory() as session:
        job = Job(sha256="a" * 64, status=status, current_stage=stage)
        session.add(job)
        session.commit()
        session.refresh(job)
        return job.id


def _build_app(tmp_path: Path) -> tuple[FastAPI, Callable[[], Session], TaskManager]:
    from app.api.endpoints.jobs import router as jobs_router

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(jobs_router, prefix="/api/v1")

    factory = _make_session_factory(tmp_path)
    tm = TaskManager()
    app.state.session_factory = factory
    app.state.task_manager = tm
    return app, factory, tm


async def test_cancel_unknown_returns_404(tmp_path: Path) -> None:
    app, _, _ = _build_app(tmp_path)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post("/api/v1/jobs/no-such/cancel")
    assert resp.status_code == 404
    body = resp.json()
    assert body["code"] == "not_found"


async def test_cancel_queued_returns_202(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    job_id = _insert_job(factory, status=JobStatus.QUEUED)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(f"/api/v1/jobs/{job_id}/cancel")
    assert resp.status_code == 202
    with factory() as session:
        job = session.get(Job, job_id)
        assert job is not None
        assert job.status == JobStatus.CANCELLED


async def test_cancel_running_calls_task_manager(tmp_path: Path) -> None:
    app, factory, tm = _build_app(tmp_path)
    job_id = _insert_job(factory, status=JobStatus.RUNNING)

    async def _slow() -> None:
        await asyncio.sleep(3600)

    task = tm.register(job_id, _slow())
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(f"/api/v1/jobs/{job_id}/cancel")
    assert resp.status_code == 202
    await asyncio.sleep(0)
    assert task.cancelled() or task.done()


async def test_cancel_done_returns_409(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    job_id = _insert_job(factory, status=JobStatus.DONE, stage=JobStage.DONE)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(f"/api/v1/jobs/{job_id}/cancel")
    assert resp.status_code == 409
    body = resp.json()
    assert body["code"] == "conflict"


async def test_cancel_failed_returns_409(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    job_id = _insert_job(factory, status=JobStatus.FAILED)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(f"/api/v1/jobs/{job_id}/cancel")
    assert resp.status_code == 409


async def test_cancel_cancelled_returns_409(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    job_id = _insert_job(factory, status=JobStatus.CANCELLED)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(f"/api/v1/jobs/{job_id}/cancel")
    assert resp.status_code == 409


@pytest.mark.parametrize("scenario", ["queued", "running"])
async def test_cancel_active_status_returns_202(
    tmp_path: Path, scenario: str
) -> None:
    app, factory, _ = _build_app(tmp_path)
    status = JobStatus.QUEUED if scenario == "queued" else JobStatus.RUNNING
    job_id = _insert_job(factory, status=status)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(f"/api/v1/jobs/{job_id}/cancel")
    assert resp.status_code == 202
