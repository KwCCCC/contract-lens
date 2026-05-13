from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401  (모델 등록)
from app.config import get_settings
from app.db import get_session
from app.models.cost_event import CostEvent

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


@pytest.fixture
def seeded_cost_events_known(tmp_path: Path) -> dict[str, Any]:
    eng = _make_engine(tmp_path / "t.db")
    parse_latencies = [100, 200, 300]
    events = [
        ("parse", parse_latencies[0], 0.10),
        ("parse", parse_latencies[1], 0.20),
        ("parse", parse_latencies[2], 0.30),
        ("extract", 150, 0.05),
        ("chat", 800, 0.40),
        ("chat", 1200, 0.50),
        ("classify", 250, 0.15),
        ("embed", 50, 0.07),
    ]
    with Session(eng) as s:
        for api, lat, cost in events:
            s.add(
                CostEvent(
                    stage="x", mode="A", api=api, model="m", latency_ms=lat, cost_usd=cost
                )
            )
        s.commit()
    document_parse_avg = sum(parse_latencies) / len(parse_latencies)
    return {
        "session_override": _seeded_session_override(eng),
        "document_parse_avg_ms": document_parse_avg,
    }


@pytest.mark.asyncio
async def test_per_api_unauthorized(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/per-api-stats")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_per_api_shape(
    monkeypatch: pytest.MonkeyPatch,
    seeded_cost_events_known: dict[str, Any],
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_session] = seeded_cost_events_known["session_override"]
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get(
                "/api/v1/admin/per-api-stats",
                headers={"x-admin-token": "s"},
            )
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 200
    items = r.json()["items"]
    for it in items:
        assert set(it.keys()) == {"api", "count", "avg_latency_ms", "sum_cost_usd"}
    apis = {it["api"] for it in items}
    assert {
        "document_parse",
        "information_extraction",
        "solar_pro_3",
        "document_classification",
    } <= apis


@pytest.mark.asyncio
async def test_per_api_avg_latency_matches(
    monkeypatch: pytest.MonkeyPatch,
    seeded_cost_events_known: dict[str, Any],
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_session] = seeded_cost_events_known["session_override"]
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get(
                "/api/v1/admin/per-api-stats",
                headers={"x-admin-token": "s"},
            )
    finally:
        app.dependency_overrides.clear()

    dp = next(it for it in r.json()["items"] if it["api"] == "document_parse")
    assert (
        abs(dp["avg_latency_ms"] - seeded_cost_events_known["document_parse_avg_ms"])
        < 1.0
    )


@pytest.mark.asyncio
async def test_per_api_empty_db_4_apis_zero(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    eng = _make_engine(tmp_path / "empty.db")
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_session] = _seeded_session_override(eng)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get(
                "/api/v1/admin/per-api-stats",
                headers={"x-admin-token": "s"},
            )
    finally:
        app.dependency_overrides.clear()

    items = r.json()["items"]
    assert len(items) == 4
    for it in items:
        assert it["count"] == 0
        assert it["avg_latency_ms"] == 0.0
        assert it["sum_cost_usd"] == 0.0
