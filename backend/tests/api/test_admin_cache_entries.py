from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401
from app.config import get_settings
from app.db import get_session
from app.models import CacheEntry, Report

SessionOverride = Callable[[], Iterator[Session]]


def _make_session_factory(
    tmp_path: Path,
) -> tuple[SessionOverride, Callable[[], Session]]:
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
    tmp_path: Path, *, seed: int = 0
) -> tuple[FastAPI, Callable[[], Session]]:
    from app.api.endpoints.admin import router as admin_router
    from app.api.exceptions import register_exception_handlers

    override, factory = _make_session_factory(tmp_path)
    with factory() as session:
        base = datetime(2026, 5, 15, tzinfo=UTC)
        for i in range(seed):
            report = Report(clean_report="{}")
            session.add(report)
            session.commit()
            session.refresh(report)
            session.add(
                CacheEntry(
                    sha256=f"{i:064x}",
                    report_id=report.id,
                    hit_count=i,
                    created_at=base + timedelta(minutes=i),
                )
            )
        session.commit()

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(admin_router, prefix="/api/v1")
    app.dependency_overrides[get_session] = override
    return app, factory


@pytest.mark.asyncio
async def test_entries_unauthorized(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _ = _build_app(tmp_path, seed=2)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/cache/entries")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_entries_empty(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _ = _build_app(tmp_path, seed=0)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(
            "/api/v1/admin/cache/entries", headers={"x-admin-token": "s"}
        )
    assert r.status_code == 200
    body = r.json()
    assert body == {"items": [], "total": 0}


@pytest.mark.asyncio
async def test_entries_returns_recent_first(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _ = _build_app(tmp_path, seed=3)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(
            "/api/v1/admin/cache/entries", headers={"x-admin-token": "s"}
        )
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 3
    assert [it["sha256"] for it in body["items"]] == [
        f"{2:064x}",
        f"{1:064x}",
        f"{0:064x}",
    ]
    first = body["items"][0]
    assert set(first.keys()) == {"sha256", "report_id", "hit_count", "created_at"}
    assert first["hit_count"] == 2


@pytest.mark.asyncio
async def test_entries_caps_at_100(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _ = _build_app(tmp_path, seed=101)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(
            "/api/v1/admin/cache/entries", headers={"x-admin-token": "s"}
        )
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 100
    assert body["total"] == 101


@pytest.mark.asyncio
async def test_delete_entry_unauthorized(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _ = _build_app(tmp_path, seed=2)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.delete(f"/api/v1/admin/cache/entries/{0:064x}")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_delete_entry_existing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from sqlmodel import select

    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, factory = _build_app(tmp_path, seed=3)
    target = f"{1:064x}"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.delete(
            f"/api/v1/admin/cache/entries/{target}",
            headers={"x-admin-token": "s"},
        )
    assert r.status_code == 200
    assert r.json() == {"deleted": True}
    with factory() as session:
        remaining = [it.sha256 for it in session.exec(select(CacheEntry)).all()]
    assert target not in remaining
    assert len(remaining) == 2


@pytest.mark.asyncio
async def test_delete_entry_missing_returns_false(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from sqlmodel import select

    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, factory = _build_app(tmp_path, seed=2)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.delete(
            f"/api/v1/admin/cache/entries/{'ff' * 32}",
            headers={"x-admin-token": "s"},
        )
    assert r.status_code == 200
    assert r.json() == {"deleted": False}
    with factory() as session:
        rows = session.exec(select(CacheEntry)).all()
    assert len(rows) == 2
