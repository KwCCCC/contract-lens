from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401  (모델 등록)
from app.config import get_settings
from app.db import get_session
from app.models.cost_event import CostEvent
from app.models.job import Job, JobStage, JobStatus
from app.services.task_manager import TaskManager

SessionOverride = Callable[[], Iterator[Session]]


def _make_session_factory(tmp_path: Path) -> tuple[SessionOverride, Callable[[], Session]]:
    engine = create_engine(
        f"sqlite:///{tmp_path}/t.db", connect_args={"check_same_thread": False}
    )
    SQLModel.metadata.create_all(engine)

    def _override() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    def _factory() -> Session:
        return Session(engine)

    return _override, _factory


def _build_app(
    tmp_path: Path,
    *,
    cost_events: list[tuple[str, float]] | None = None,
    done_jobs: int = 0,
    running_tasks: int = 0,
) -> tuple[FastAPI, SessionOverride, TaskManager]:
    from app.api.endpoints.admin import router as admin_router
    from app.api.exceptions import register_exception_handlers

    override, factory = _make_session_factory(tmp_path)
    with factory() as session:
        for api, cost in cost_events or []:
            session.add(
                CostEvent(stage="x", mode="A", api=api, model="m", cost_usd=cost)
            )
        for i in range(done_jobs):
            session.add(
                Job(
                    sha256=f"{i:064x}",
                    status=JobStatus.DONE,
                    current_stage=JobStage.DONE,
                )
            )
        session.commit()

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(admin_router, prefix="/api/v1")

    tm = TaskManager()

    async def _noop() -> None:
        await asyncio.sleep(3600)

    for i in range(running_tasks):
        tm.register(f"job-{i}", _noop())

    app.state.task_manager = tm
    app.dependency_overrides[get_session] = override
    return app, override, tm


@pytest.mark.asyncio
async def test_admin_stats_unauthorized(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _, _ = _build_app(tmp_path)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/stats")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_admin_stats_shape(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _, _ = _build_app(
        tmp_path,
        cost_events=[("parse", 0.10), ("chat", 0.05)],
        done_jobs=2,
        running_tasks=1,
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/stats", headers={"x-admin-token": "s"})
    assert r.status_code == 200
    body = r.json()
    assert set(body.keys()) == {
        "running_jobs",
        "total_cost_usd",
        "cost_per_analysis_usd",
    }
    assert isinstance(body["running_jobs"], int)
    assert isinstance(body["total_cost_usd"], int | float)
    assert isinstance(body["cost_per_analysis_usd"], int | float)


@pytest.mark.asyncio
async def test_admin_stats_running_jobs_from_task_manager(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _, _ = _build_app(tmp_path, running_tasks=3)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/stats", headers={"x-admin-token": "s"})
    assert r.status_code == 200
    assert r.json()["running_jobs"] == 3


@pytest.mark.asyncio
async def test_admin_stats_cost_per_analysis(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    events: list[tuple[str, float]] = [
        ("parse", 0.10),
        ("extract", 0.20),
        ("chat", 0.40),
    ]
    total = sum(c for _, c in events)
    done_jobs = 2
    app, _, _ = _build_app(tmp_path, cost_events=events, done_jobs=done_jobs)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/stats", headers={"x-admin-token": "s"})
    body = r.json()
    assert abs(body["total_cost_usd"] - total) < 1e-6
    assert abs(body["cost_per_analysis_usd"] - total / done_jobs) < 1e-6


@pytest.mark.asyncio
async def test_admin_stats_zero_analyses_returns_zero(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _, _ = _build_app(tmp_path, cost_events=[("parse", 0.5)], done_jobs=0)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/stats", headers={"x-admin-token": "s"})
    body = r.json()
    assert body["cost_per_analysis_usd"] == 0.0


# unused imports guarded
_: Any = None
