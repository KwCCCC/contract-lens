from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401  (모델 등록)
from app.config import get_settings
from app.db import get_session
from app.models.job import Job, JobStage, JobStatus

SessionOverride = Callable[[], Iterator[Session]]


def _make_engine(db_path: Path) -> Engine:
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
    return eng


def _seeded_session_override(eng: Engine) -> SessionOverride:
    def _get_test_session() -> Iterator[Session]:
        with Session(eng) as session:
            yield session

    return _get_test_session


def _add_job(
    session: Session,
    *,
    status: JobStatus,
    last_error_type: str | None,
    completed_at: datetime | None,
) -> None:
    session.add(
        Job(
            status=status,
            current_stage=JobStage.DONE,
            last_error_type=last_error_type,
            completed_at=completed_at,
        )
    )


@pytest.fixture
def seeded_jobs_with_errors(tmp_path: Path) -> SessionOverride:
    eng = _make_engine(tmp_path / "t.db")
    now = datetime.now(UTC)
    with Session(eng) as s:
        _add_job(
            s,
            status=JobStatus.FAILED,
            last_error_type="upstage_quota",
            completed_at=now - timedelta(seconds=30),
        )
        _add_job(
            s,
            status=JobStatus.FAILED,
            last_error_type="upstage_quota",
            completed_at=now - timedelta(seconds=60),
        )
        _add_job(
            s,
            status=JobStatus.CANCELLED,
            last_error_type="user_cancelled",
            completed_at=now - timedelta(seconds=120),
        )
        s.commit()
    return _seeded_session_override(eng)


@pytest.fixture
def seeded_jobs_old_and_new_errors(tmp_path: Path) -> SessionOverride:
    eng = _make_engine(tmp_path / "t.db")
    now = datetime.now(UTC)
    with Session(eng) as s:
        _add_job(
            s,
            status=JobStatus.FAILED,
            last_error_type="upstage_quota",
            completed_at=now - timedelta(seconds=60),
        )
        _add_job(
            s,
            status=JobStatus.FAILED,
            last_error_type="stale_old",
            completed_at=now - timedelta(seconds=600),
        )
        s.commit()
    return _seeded_session_override(eng)


@pytest.mark.asyncio
async def test_recent_errors_unauthorized(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/recent-errors")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_recent_errors_no_raw_exception(
    monkeypatch: pytest.MonkeyPatch,
    seeded_jobs_with_errors: SessionOverride,
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_session] = seeded_jobs_with_errors
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get(
                "/api/v1/admin/recent-errors",
                headers={"x-admin-token": "s"},
            )
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 200
    body_text = r.text
    assert "Traceback" not in body_text
    assert "PermissionError" not in body_text
    assert "/Users/" not in body_text
    for it in r.json()["items"]:
        assert set(it.keys()) <= {"error_type", "count", "last_at"}


@pytest.mark.asyncio
async def test_recent_errors_5min_window(
    monkeypatch: pytest.MonkeyPatch,
    seeded_jobs_old_and_new_errors: SessionOverride,
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_session] = seeded_jobs_old_and_new_errors
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get(
                "/api/v1/admin/recent-errors",
                headers={"x-admin-token": "s"},
            )
    finally:
        app.dependency_overrides.clear()

    types = {it["error_type"] for it in r.json()["items"]}
    assert "upstage_quota" in types
    assert "stale_old" not in types


@pytest.mark.asyncio
async def test_recent_errors_sorted_count_desc(
    monkeypatch: pytest.MonkeyPatch,
    seeded_jobs_with_errors: SessionOverride,
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_session] = seeded_jobs_with_errors
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get(
                "/api/v1/admin/recent-errors",
                headers={"x-admin-token": "s"},
            )
    finally:
        app.dependency_overrides.clear()

    counts = [it["count"] for it in r.json()["items"]]
    assert counts == sorted(counts, reverse=True)
