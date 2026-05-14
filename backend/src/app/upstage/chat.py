import asyncio
import time
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.config import get_settings
from app.upstage import pricing
from app.upstage.client import SEMAPHORE_TABLE, UPSTAGE_API_BASE
from app.upstage.errors import UpstageSchemaMismatch

_transport: httpx.AsyncBaseTransport | None = None

_CHAT_URL = "/v1/chat/completions"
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
    settings = get_settings()
    sem = SEMAPHORE_TABLE["chat"]
    headers = {
        "Authorization": f"Bearer {settings.upstage_api_key}",
        "Content-Type": "application/json",
    }
    # temperature 기본 0 — 법률 분석·추출은 결정적이어야 한다.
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

    last_error: httpx.HTTPStatusError | None = None

    async with (
        sem,
        httpx.AsyncClient(
            base_url=UPSTAGE_API_BASE,
            headers=headers,
            timeout=httpx.Timeout(_TIMEOUT_SEC),
            transport=_transport,
        ) as client,
    ):
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            started = time.monotonic()
            response = await client.post(_CHAT_URL, json=body)
            if response.status_code == 429 or response.status_code >= 500:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as e:
                    last_error = e
                    if attempt >= _MAX_ATTEMPTS:
                        raise
                    await asyncio.sleep(_RATE_LIMIT_BACKOFF_BASE_SEC * (2 ** (attempt - 1)))
                    continue
            response.raise_for_status()
            payload = response.json()
            latency_ms = int((time.monotonic() - started) * 1000)
            await pricing.record_cost(
                "chat",
                stage=stage,
                response_json=payload,
                latency_ms=latency_ms,
                model=body["model"],
            )
            return _parse_response(payload)

    assert last_error is not None
    raise last_error
