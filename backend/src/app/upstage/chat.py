from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.config import get_settings
from app.upstage.client import _upstage_call
from app.upstage.errors import UpstageSchemaMismatch

_transport: httpx.AsyncBaseTransport | None = None

_TIMEOUT_SEC = 120.0
_MAX_ATTEMPTS = 4
_RATE_LIMIT_BACKOFF_BASE_SEC = 2.0
_DEFAULT_MODEL = "solar-pro2"

SOLAR_SEED_SUPPORTED: bool = get_settings().solar_seed_supported


class ChatResponse(BaseModel):
    content: str
    usage: dict[str, Any] = Field(default_factory=dict)
    raw: dict[str, Any] = Field(default_factory=dict)


def json_mode_response_format() -> dict[str, str]:
    return {"type": "json_object"}


def _parse_response(payload: dict[str, Any]) -> ChatResponse:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        raise UpstageSchemaMismatch("Solar chat 응답에 choices 가 없습니다")
    first = choices[0] if isinstance(choices[0], dict) else None
    if not isinstance(first, dict):
        raise UpstageSchemaMismatch("Solar chat 응답에 choices[0] 가 없습니다")
    finish_reason = first.get("finish_reason")
    if finish_reason == "length":
        raise UpstageSchemaMismatch(
            "Solar chat 응답이 max_tokens 도달로 짤렸습니다 (finish_reason=length)"
        )
    message = first.get("message")
    if not isinstance(message, dict):
        raise UpstageSchemaMismatch("Solar chat 응답에 message 객체가 없습니다")
    content = message.get("content")
    if not isinstance(content, str):
        raise UpstageSchemaMismatch("Solar chat 응답에 content 문자열이 없습니다")
    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
    return ChatResponse(content=content, usage=usage or {}, raw=payload)


async def chat(
    messages: list[dict[str, Any]],
    response_format: dict[str, Any] | None = None,
    seed: int | None = None,
    model: str | None = None,
    max_tokens: int | None = None,
    stage: str = "classifying",
    temperature: float = 0.0,
) -> ChatResponse:
    body: dict[str, Any] = {
        "model": model or _DEFAULT_MODEL,
        "messages": messages,
        "temperature": temperature,
    }
    if response_format is not None:
        body["response_format"] = response_format
    if seed is not None and SOLAR_SEED_SUPPORTED:
        body["seed"] = seed
    if max_tokens is not None:
        body["max_tokens"] = max_tokens

    response = await _upstage_call(
        "chat",
        json_body=body,
        timeout=_TIMEOUT_SEC,
        max_attempts=_MAX_ATTEMPTS,
        cost_stage=stage,
        cost_model=body["model"],
        backoff_base=_RATE_LIMIT_BACKOFF_BASE_SEC,
        transport=_transport,
    )
    return _parse_response(response.json())
