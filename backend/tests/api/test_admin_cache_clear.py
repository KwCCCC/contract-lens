from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlmodel import Session, SQLModel, create_engine, select

import app.models  # noqa: F401  (모델 등록)
from app.cache.repository import insert_cache_entry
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
    tmp_path: Path, *, seed_entries: int = 0
) -> tuple[FastAPI, SessionOverride, Callable[[], Session]]:
    from app.api.endpoints.admin import router as admin_router
    from app.api.exceptions import register_exception_handlers

    override, factory = _make_session_factory(tmp_path)
    with factory() as session:
        for i in range(seed_entries):
            report = Report(clean_report="{}")
            session.add(report)
            session.commit()
            session.refresh(report)
            insert_cache_entry(session, sha=f"{i:064x}", report_id=report.id)
        session.commit()

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(admin_router, prefix="/api/v1")
    app.dependency_overrides[get_session] = override
    return app, override, factory


@pytest.mark.asyncio
async def test_admin_cache_clear_unauthorized(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _, _ = _build_app(tmp_path, seed_entries=2)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post("/api/v1/admin/cache/clear")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_admin_cache_clear_deletes_all_entries(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _, factory = _build_app(tmp_path, seed_entries=3)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post(
            "/api/v1/admin/cache/clear", headers={"x-admin-token": "s"}
        )
    assert r.status_code == 200
    assert r.json() == {"deleted": 3}
    with factory() as session:
        assert session.exec(select(CacheEntry)).all() == []
        assert session.exec(select(Report)).all() != []


@pytest.mark.asyncio
async def test_admin_cache_clear_empty_returns_zero(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    app, _, _ = _build_app(tmp_path, seed_entries=0)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post(
            "/api/v1/admin/cache/clear", headers={"x-admin-token": "s"}
        )
    assert r.status_code == 200
    assert r.json() == {"deleted": 0}
