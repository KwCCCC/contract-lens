from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401
from app.api.endpoints.chatbot import router as chatbot_router
from app.api.exceptions import register_exception_handlers
from app.upstage.chat import ChatResponse


def _make_engine(tmp_path: object) -> Engine:
    eng = create_engine(
        f"sqlite:///{tmp_path}/chatbot_test.db",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(eng)
    return eng


def _build_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(chatbot_router, prefix="/api/v1")
    return app


@pytest.fixture
def app_and_engine(tmp_path: object) -> tuple[FastAPI, Engine]:
    eng = _make_engine(tmp_path)
    application = _build_app()
    return application, eng


@pytest.fixture
def patch_solar(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake(messages: object, **kw: object) -> ChatResponse:
        return ChatResponse(
            content="일반적으로 ...",
            usage={"prompt_tokens": 100, "completion_tokens": 50},
        )

    monkeypatch.setattr("app.services.chatbot.service.solar_chat", fake)


def test_chatbot_returns_200_within_limit(
    app_and_engine: tuple[FastAPI, Engine],
    monkeypatch: pytest.MonkeyPatch,
    patch_solar: None,
) -> None:
    application, eng = app_and_engine

    monkeypatch.setattr("app.services.package.engine", eng)
    monkeypatch.setattr("app.services.chatbot.service.insert_cost_event", _noop_insert)

    from app.services.package import create_package_token

    token = create_package_token()
    with TestClient(application) as client:
        res = client.post(
            "/api/v1/chatbot/messages",
            json={"package_token": token, "message": "근로기준법 §36 이 뭔가요?"},
        )
    assert res.status_code == 200, res.text
    body = res.json()
    assert "일반적으로" in body["content"]
    assert body["used"] == 1
    assert body["limit"] == 50


def test_chatbot_returns_401_for_invalid_token(
    app_and_engine: tuple[FastAPI, Engine],
    monkeypatch: pytest.MonkeyPatch,
    patch_solar: None,
) -> None:
    application, eng = app_and_engine
    monkeypatch.setattr("app.services.package.engine", eng)

    with TestClient(application) as client:
        res = client.post(
            "/api/v1/chatbot/messages",
            json={"package_token": "bad", "message": "..."},
        )
    assert res.status_code == 401
    body = res.json()
    detail = body.get("detail", {})
    code = detail.get("code") if isinstance(detail, dict) else body.get("code")
    assert code == "invalid_package_token"


def test_chatbot_returns_429_when_limit_reached(
    app_and_engine: tuple[FastAPI, Engine],
    monkeypatch: pytest.MonkeyPatch,
    patch_solar: None,
) -> None:
    application, eng = app_and_engine

    monkeypatch.setattr("app.services.package.engine", eng)
    monkeypatch.setattr("app.services.chatbot.service.insert_cost_event", _noop_insert)

    from app.models.cost_event import CostEvent
    from app.services.package import create_package_token, verify_package_token

    token = create_package_token()
    pkg = verify_package_token(token)
    assert pkg is not None

    with Session(eng) as s:
        for _ in range(50):
            s.add(
                CostEvent(
                    stage="chatbot",
                    mode="live",
                    api="chat",
                    model="solar-pro2",
                    input_tokens=10,
                    output_tokens=5,
                    cost_usd=0.0001,
                    latency_ms=50,
                    package_id=pkg.id,
                )
            )
        s.commit()

    with TestClient(application) as client:
        res = client.post(
            "/api/v1/chatbot/messages",
            json={"package_token": token, "message": "..."},
        )
    assert res.status_code == 429
    body = res.json()
    detail = body.get("detail", {})
    code = detail.get("code") if isinstance(detail, dict) else body.get("code")
    assert code == "message_limit_reached"


async def _noop_insert(event: object) -> None:
    return
