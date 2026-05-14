from __future__ import annotations

import json

import httpx
import pytest

from app.upstage import chat as chat_module
from app.upstage.chat import ChatResponse, chat, json_mode_response_format
from app.upstage.errors import UpstageSchemaMismatch


async def test_chat_returns_response(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": '{"result": "OK"}'}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            },
        )

    monkeypatch.setattr(chat_module, "_transport", httpx.MockTransport(handler))
    r = await chat(
        messages=[{"role": "user", "content": "비교 결과 JSON 으로"}],
        response_format=json_mode_response_format(),
        seed=42,
    )
    assert isinstance(r, ChatResponse)
    assert r.content == '{"result": "OK"}'
    assert r.usage["prompt_tokens"] == 10


def test_json_mode_helper_shape() -> None:
    fmt = json_mode_response_format()
    assert fmt["type"] == "json_object"


async def test_seed_omitted_when_solar_seed_unsupported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(chat_module, "SOLAR_SEED_SUPPORTED", False)
    captured: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.read()
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "{}"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1},
            },
        )

    monkeypatch.setattr(chat_module, "_transport", httpx.MockTransport(handler))
    await chat(
        messages=[{"role": "user", "content": "x"}], response_format=None, seed=42
    )
    body = json.loads(captured["body"])
    assert "seed" not in body


async def test_seed_included_when_supported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chat_module, "SOLAR_SEED_SUPPORTED", True)
    captured: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.read()
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "{}"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1},
            },
        )

    monkeypatch.setattr(chat_module, "_transport", httpx.MockTransport(handler))
    await chat(
        messages=[{"role": "user", "content": "x"}], response_format=None, seed=42
    )
    body = json.loads(captured["body"])
    assert body.get("seed") == 42


async def test_temperature_zero_in_request_body_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """기본 temperature 는 0 — 법률 분석은 결정적이어야 한다."""
    captured: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.read()
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "{}"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1},
            },
        )

    monkeypatch.setattr(chat_module, "_transport", httpx.MockTransport(handler))
    await chat(messages=[{"role": "user", "content": "x"}])
    body = json.loads(captured["body"])
    assert body["temperature"] == 0


async def test_chat_missing_content_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {}}], "usage": {}})

    monkeypatch.setattr(chat_module, "_transport", httpx.MockTransport(handler))
    with pytest.raises(UpstageSchemaMismatch):
        await chat(messages=[{"role": "user", "content": "x"}])


async def test_chat_retries_on_5xx(monkeypatch: pytest.MonkeyPatch) -> None:
    count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal count
        count += 1
        return httpx.Response(500, text="boom")

    monkeypatch.setattr(chat_module, "_transport", httpx.MockTransport(handler))
    monkeypatch.setattr(chat_module, "_RATE_LIMIT_BACKOFF_BASE_SEC", 0.0)
    with pytest.raises(httpx.HTTPStatusError):
        await chat(messages=[{"role": "user", "content": "x"}])
    assert count == 4
