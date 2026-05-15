from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any

import httpx

from app.services.multiagent.loop import LlmCall
from app.upstage.client import _upstage_call

logger = logging.getLogger(__name__)

_MODEL = "solar-pro3"
_MAX_TOKENS = 32768
_RATE_LIMIT_MAX_RETRIES = 4

_BUCKET_CAPACITY = 80.0
_BUCKET_REFILL_PER_SEC = 80.0 / 60.0


class _TokenBucket:
    def __init__(self, capacity: float, refill_per_sec: float):
        self.capacity = capacity
        self.refill_per_sec = refill_per_sec
        self.tokens = capacity
        self.last_refill = time.monotonic()
        self.lock = asyncio.Lock()

    async def acquire(self) -> None:
        while True:
            async with self.lock:
                now = time.monotonic()
                elapsed = now - self.last_refill
                self.tokens = min(
                    self.capacity, self.tokens + elapsed * self.refill_per_sec
                )
                self.last_refill = now
                if self.tokens >= 1:
                    self.tokens -= 1
                    return
                wait_sec = (1.0 - self.tokens) / self.refill_per_sec
            await asyncio.sleep(wait_sec)


_global_bucket = _TokenBucket(_BUCKET_CAPACITY, _BUCKET_REFILL_PER_SEC)


def _strip_surrogates(value: str | None) -> str | None:
    """Solar 가 깨진 한국어 조각으로 보내는 unpaired UTF-16 surrogate 제거.

    surrogate 가 남으면 하류 SSE 직렬화(UTF-8 인코딩)에서 스트림이 죽는다.
    """
    if value is None:
        return None
    return value.encode("utf-8", "ignore").decode("utf-8")


def _parse_chat_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Solar chat completion 응답 → {"content": str|None, "tool_calls": [...]}.

    content / tool args 의 surrogate 를 파싱 전·후로 제거한다.
    """
    choices = payload.get("choices") or []
    if not choices:
        return {"content": None, "tool_calls": []}
    first = choices[0] or {}
    finish_reason = first.get("finish_reason")
    if finish_reason == "length":
        logger.warning("solar response truncated by length cap")
    message = first.get("message") or {}
    content = _strip_surrogates(message.get("content"))
    raw_tool_calls = message.get("tool_calls") or []

    tool_calls: list[dict[str, Any]] = []
    for tc in raw_tool_calls:
        if not isinstance(tc, dict):
            continue
        fn = tc.get("function") or {}
        name = fn.get("name")
        args_str = fn.get("arguments") or "{}"
        if isinstance(args_str, str):
            clean = _strip_surrogates(args_str) or "{}"
            try:
                args = json.loads(clean)
            except json.JSONDecodeError:
                logger.warning("solar tool args not JSON: %s", clean[:120])
                args = {}
        else:
            args = args_str or {}
        tool_calls.append({"id": tc.get("id") or "", "name": name, "args": args})

    return {"content": content, "tool_calls": tool_calls}


def _build_request_body(
    messages: list[dict[str, Any]],
    tool_schemas: list[dict[str, Any]],
    force_tool: str | None,
) -> dict[str, Any]:
    """Solar chat completion 요청 body. temperature=0 — 법률 분석은 결정적이어야
    하며 비-0 temperature 가 prebake 샘플의 run-to-run variance 의 주원인이었다.
    """
    body: dict[str, Any] = {
        "model": _MODEL,
        "messages": messages,
        "max_tokens": _MAX_TOKENS,
        "temperature": 0,
    }
    if tool_schemas:
        body["tools"] = tool_schemas
        if force_tool:
            body["tool_choice"] = {
                "type": "function",
                "function": {"name": force_tool},
            }
        else:
            body["tool_choice"] = "auto"
    return body


def make_solar_chat_caller(timeout_sec: float) -> LlmCall:
    """OpenAI-compatible function calling. Solar native tools parameter.

    llm_call(messages, tool_schemas) returns:
      {"content": str|None, "tool_calls": [{"id": str, "name": str, "args": dict}]}
    """

    async def llm_call(
        messages: list[dict[str, Any]],
        tool_schemas: list[dict[str, Any]],
        force_tool: str | None = None,
    ) -> dict[str, Any]:
        await _global_bucket.acquire()
        body = _build_request_body(messages, tool_schemas, force_tool)
        try:
            response = await _upstage_call(
                "chat",
                json_body=body,
                timeout=timeout_sec,
                max_attempts=_RATE_LIMIT_MAX_RETRIES,
                cost_stage="comparing",
                cost_model=_MODEL,
            )
        except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError, TimeoutError) as e:
            logger.warning("solar tools call failed: %s", e)
            return {"content": None, "tool_calls": []}
        return _parse_chat_payload(response.json())

    return llm_call
