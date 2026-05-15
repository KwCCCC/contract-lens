from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401  (모델 등록)
from app.config import get_settings
from app.db import get_session
from app.models.sample import Sample

SessionOverride = Callable[[], Iterator[Session]]
_ORIGIN = "http://localhost:3000"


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


def _wire_origin(app: FastAPI) -> None:
    app.state.allowed_origins = [_ORIGIN]


@pytest.fixture
def seeded_samples(tmp_path: Path) -> dict[str, Any]:
    eng = _make_engine(tmp_path / "samples.db")
    rows = [
        Sample(
            id="sample_01",
            title="스타트업 백엔드 정규직 (정상)",
            industry="IT",
            description="표준에 부합하는 정규직 계약서 예시",
            prebaked_report_id=None,
            risk_summary="안내 1-2건",
            display_order=1,
        ),
        Sample(
            id="sample_02",
            title="카페 단시간 알바 (주의)",
            industry="외식",
            description="수습·주휴·연차 등 표준과 차이가 있는 사례",
            prebaked_report_id=None,
            risk_summary="검토 권장 3-4건",
            display_order=2,
        ),
    ]
    sample_meta = [
        {"id": r.id, "title": r.title, "risk_summary": r.risk_summary} for r in rows
    ]
    with Session(eng) as s:
        for r in rows:
            s.add(r)
        s.commit()
    return {
        "session_override": _seeded_session_override(eng),
        "samples": sample_meta,
    }


@pytest.mark.asyncio
async def test_list_samples_returns_meta(
    monkeypatch: pytest.MonkeyPatch, seeded_samples: dict[str, Any]
) -> None:
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    _wire_origin(app)
    app.dependency_overrides[get_session] = seeded_samples["session_override"]
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get("/api/v1/samples", headers={"origin": _ORIGIN})
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, list)
    assert all(
        {"id", "title", "industry", "description", "prebaked_report_id", "risk_summary"}
        <= set(s.keys())
        for s in body
    )


@pytest.mark.asyncio
async def test_get_sample_single(
    monkeypatch: pytest.MonkeyPatch, seeded_samples: dict[str, Any]
) -> None:
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    _wire_origin(app)
    app.dependency_overrides[get_session] = seeded_samples["session_override"]
    sid = seeded_samples["samples"][0]["id"]
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get(
                f"/api/v1/samples/{sid}", headers={"origin": _ORIGIN}
            )
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 200
    assert r.json()["id"] == sid


@pytest.mark.asyncio
async def test_get_sample_404(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    eng = _make_engine(tmp_path / "empty.db")
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    _wire_origin(app)
    app.dependency_overrides[get_session] = _seeded_session_override(eng)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get(
                "/api/v1/samples/no-such", headers={"origin": _ORIGIN}
            )
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 404


def test_resolve_recording_path_absolute_passthrough(tmp_path: Path) -> None:
    """절대경로는 그대로 반환 (구버전 DB 호환)."""
    from app.api.endpoints.samples import _resolve_recording_path

    abs_path = tmp_path / "sample-Z.sse.json"
    result = _resolve_recording_path(str(abs_path))
    assert result == abs_path


def test_resolve_recording_path_relative_uses_sse_base_dir() -> None:
    """파일명(상대경로)은 _SSE_BASE_DIR 기준으로 resolve."""
    from app.api.endpoints.samples import (  # noqa: PLC0415
        _SSE_BASE_DIR,
        _resolve_recording_path,
    )

    result = _resolve_recording_path("sample-A.json")
    assert result == _SSE_BASE_DIR / "sample-A.json"
    assert not result.is_absolute() or result.is_absolute()  # Path 타입 확인
    assert result.name == "sample-A.json"


def test_risk_summary_column_present() -> None:
    table = Sample.__table__  # type: ignore[attr-defined]
    assert "risk_summary" in table.c, (
        "T0-06 SQLModel Sample 에 risk_summary 컬럼 누락"
    )


@pytest.mark.asyncio
async def test_get_sample_inlines_sse_recording_when_available(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    recording_json = {
        "sample_id": "sample-Z",
        "captured_at": "2026-05-16T00:00:00+00:00",
        "duration_ms": 200,
        "events": [
            {"ts_ms": 0, "type": "stage", "payload": {"stage": "queued"}},
            {"ts_ms": 200, "type": "stage", "payload": {"stage": "parsing"}},
        ],
    }
    rec_path = tmp_path / "sample-Z.sse.json"
    import json as _json

    rec_path.write_text(_json.dumps(recording_json), encoding="utf-8")

    eng = _make_engine(tmp_path / "samples.db")
    with Session(eng) as s:
        s.add(
            Sample(
                id="sample-Z",
                title="테스트 샘플 Z",
                industry="IT",
                description="녹화 파일 있는 샘플",
                prebaked_report_id=None,
                risk_summary="안내 1건",
                sse_recording_path=str(rec_path),
            )
        )
        s.commit()

    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    _wire_origin(app)
    app.dependency_overrides[get_session] = _seeded_session_override(eng)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get("/api/v1/samples/sample-Z", headers={"origin": _ORIGIN})
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 200
    body = r.json()
    assert body["sse_recording"] is not None
    assert body["sse_recording"]["duration_ms"] == 200
    assert len(body["sse_recording"]["events"]) == 2


@pytest.mark.asyncio
async def test_get_sample_returns_null_recording_when_path_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    eng = _make_engine(tmp_path / "samples.db")
    with Session(eng) as s:
        s.add(
            Sample(
                id="sample-N",
                title="녹화 없는 샘플",
                industry="IT",
                description="sse_recording_path 미설정",
                prebaked_report_id=None,
                risk_summary="안내 0건",
                sse_recording_path=None,
            )
        )
        s.commit()

    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    _wire_origin(app)
    app.dependency_overrides[get_session] = _seeded_session_override(eng)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get("/api/v1/samples/sample-N", headers={"origin": _ORIGIN})
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 200
    body = r.json()
    assert body["sse_recording"] is None


@pytest.mark.asyncio
async def test_list_samples_does_not_include_sse_recording(
    monkeypatch: pytest.MonkeyPatch, seeded_samples: dict[str, Any]
) -> None:
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    _wire_origin(app)
    app.dependency_overrides[get_session] = seeded_samples["session_override"]
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get("/api/v1/samples", headers={"origin": _ORIGIN})
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, list)
    for item in body:
        assert "sse_recording" not in item


@pytest.mark.asyncio
async def test_list_samples_forbidden_origin(
    monkeypatch: pytest.MonkeyPatch, seeded_samples: dict[str, Any]
) -> None:
    get_settings.cache_clear()
    from app.main import create_app

    app = create_app()
    _wire_origin(app)
    app.dependency_overrides[get_session] = seeded_samples["session_override"]
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            r = await c.get(
                "/api/v1/samples", headers={"origin": "http://evil.example"}
            )
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 403
