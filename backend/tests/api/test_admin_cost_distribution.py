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
def seeded_cost_events_3_apis(tmp_path: Path) -> SessionOverride:
    eng = _make_engine(tmp_path / "t1.db")
    with Session(eng) as s:
        s.add(CostEvent(stage="parsing", mode="A", api="parse", model="m", cost_usd=0.5))
        s.add(CostEvent(stage="extracting", mode="A", api="extract", model="m", cost_usd=0.3))
        s.add(
            CostEvent(
                stage="classifying",
                mode="A",
                api="classify",
                model="m",
                cost_usd=0.2,
            )
        )
        s.commit()
    return _seeded_session_override(eng)


@pytest.fixture
def seeded_cost_events_known(tmp_path: Path) -> dict[str, Any]:
    eng = _make_engine(tmp_path / "t2.db")
    events = [
        ("parse", 0.10),
        ("parse", 0.20),
        ("extract", 0.05),
        ("chat", 0.40),
        ("classify", 0.15),
        ("embed", 0.07),
    ]
    total = sum(c for _, c in events)
    with Session(eng) as s:
        for api, cost in events:
            s.add(CostEvent(stage="x", mode="A", api=api, model="m", cost_usd=cost))
        s.commit()
    return {
        "session_override": _seeded_session_override(eng),
        "total_usd": total,
    }


@pytest.mark.asyncio
async def test_cost_distribution_unauthorized(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/cost-distribution")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_cost_distribution_all_4_apis_present(
    monkeypatch: pytest.MonkeyPatch,
    seeded_cost_events_3_apis: SessionOverride,
) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_session] = seeded_cost_events_3_apis
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get(
                "/api/v1/admin/cost-distribution",
                headers={"x-admin-token": "s"},
            )
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 200
    body = r.json()
    apis = {it["api"] for it in body["items"]}
    assert apis == {
        "document_parse",
        "information_extraction",
        "solar_pro_3",
        "document_classification",
    }
    assert len(body["items"]) == 4
    by_api = {it["api"]: it["cost_usd"] for it in body["items"]}
    assert by_api["solar_pro_3"] == 0.0


@pytest.mark.asyncio
async def test_cost_distribution_sum_matches(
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
                "/api/v1/admin/cost-distribution",
                headers={"x-admin-token": "s"},
            )
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 200
    items = r.json()["items"]
    total = sum(it["cost_usd"] for it in items)
    assert abs(total - seeded_cost_events_known["total_usd"]) < 1e-6


@pytest.mark.asyncio
async def test_cost_distribution_sorted_desc(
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
                "/api/v1/admin/cost-distribution",
                headers={"x-admin-token": "s"},
            )
    finally:
        app.dependency_overrides.clear()

    costs = [it["cost_usd"] for it in r.json()["items"]]
    assert costs == sorted(costs, reverse=True)
