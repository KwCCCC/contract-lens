from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlmodel import SQLModel, create_engine

import app.models  # noqa: F401
from app.api.endpoints.packages import router as packages_router
from app.api.exceptions import register_exception_handlers


def _make_engine(tmp_path: object) -> Engine:
    eng = create_engine(
        f"sqlite:///{tmp_path}/packages_test.db",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(eng)
    return eng


def _build_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(packages_router, prefix="/api/v1")
    return app


@pytest.fixture
def app_and_engine(tmp_path: object) -> tuple[FastAPI, Engine]:
    eng = _make_engine(tmp_path)
    application = _build_app()
    return application, eng


def test_create_order_returns_package_token(
    app_and_engine: tuple[FastAPI, Engine],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    application, eng = app_and_engine
    monkeypatch.setattr("app.services.package.engine", eng)

    with TestClient(application) as client:
        res = client.post("/api/v1/packages/orders", json={"package_kind": "labor_grievance"})
    assert res.status_code == 201, res.text
    body = res.json()
    assert "package_token" in body and len(body["package_token"]) > 20
    assert body["expires_in_seconds"] >= 86000


def test_create_order_rejects_unknown_kind(
    app_and_engine: tuple[FastAPI, Engine],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    application, eng = app_and_engine
    monkeypatch.setattr("app.services.package.engine", eng)

    with TestClient(application) as client:
        res = client.post("/api/v1/packages/orders", json={"package_kind": "unknown"})
    assert res.status_code == 422
