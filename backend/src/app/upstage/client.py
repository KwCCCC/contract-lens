from __future__ import annotations

import asyncio
import time
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any

import httpx
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random,
)

from app.config import get_settings
from app.upstage import pricing

UPSTAGE_API_BASE = "https://api.upstage.ai"
DEFAULT_TIMEOUT_SEC = 30.0


@dataclass
class RetryConfig:
    max_attempts: int = 2
    wait_seconds: float = 5.0
    jitter: float = 2.0


SEMAPHORE_TABLE: dict[str, asyncio.Semaphore] = {
    "parse": asyncio.Semaphore(1),
    "extract": asyncio.Semaphore(2),
    "classify": asyncio.Semaphore(2),
    "chat": asyncio.Semaphore(5),
    "embed": asyncio.Semaphore(1),
}

_API_URL: dict[str, str] = {
    "parse": "/v1/document-digitization",
    "extract": "/v1/information-extraction",
    "classify": "/v1/document-classification",
    "chat": "/v1/chat/completions",
    "embed": "/v1/embeddings",
}


CostHook = Callable[..., Coroutine[Any, Any, None]]
_COST_HOOK: CostHook | None = None
_PENDING_HOOK_TASKS: set[asyncio.Task[None]] = set()
_global_transport: httpx.AsyncBaseTransport | None = None


def set_cost_hook(hook: CostHook | None) -> None:
    global _COST_HOOK
    _COST_HOOK = hook


class UpstageClient:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = UPSTAGE_API_BASE,
        timeout: float = DEFAULT_TIMEOUT_SEC,
        retry: RetryConfig | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._api_key = api_key
        self._retry = retry if retry is not None else RetryConfig()
        self._client: httpx.AsyncClient = httpx.AsyncClient(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=httpx.Timeout(timeout),
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        cfg = self._retry
        wait_low = max(cfg.wait_seconds - cfg.jitter, 0.0)
        wait_high = cfg.wait_seconds + cfg.jitter
        retrying: AsyncRetrying = AsyncRetrying(
            stop=stop_after_attempt(cfg.max_attempts),
            wait=wait_random(wait_low, wait_high),
            retry=retry_if_exception_type(
                (httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError)
            ),
            reraise=True,
        )
        async for attempt in retrying:
            with attempt:
                response = await self._client.request(method, url, **kwargs)
                if response.status_code >= 500:
                    response.raise_for_status()
                return response
        raise RuntimeError("tenacity AsyncRetrying exited without yielding")


async def _upstage_call(
    api: str,
    *,
    stage: str,
    mode: str,
    job_id: str,
    method: str = "POST",
    json_body: dict[str, Any] | None = None,
    model: str = "",
    **kwargs: Any,
) -> httpx.Response:
    url = _API_URL[api]
    settings = get_settings()
    sem = SEMAPHORE_TABLE[api]
    headers = {
        "Authorization": f"Bearer {settings.upstage_api_key}",
        "Content-Type": "application/json",
    }
    started = time.monotonic()
    async with (
        sem,
        httpx.AsyncClient(
            base_url=UPSTAGE_API_BASE,
            headers=headers,
            timeout=httpx.Timeout(DEFAULT_TIMEOUT_SEC),
            transport=_global_transport,
        ) as client,
    ):
        request_kwargs: dict[str, Any] = dict(kwargs)
        if json_body is not None:
            request_kwargs["json"] = json_body
        response = await client.request(method, url, **request_kwargs)

    latency_ms = int((time.monotonic() - started) * 1000)

    legacy_hook = _COST_HOOK
    if legacy_hook is not None:
        legacy_task = asyncio.create_task(
            legacy_hook(
                api=api, stage=stage, mode=mode, job_id=job_id, response=response
            )
        )
        _PENDING_HOOK_TASKS.add(legacy_task)
        legacy_task.add_done_callback(_PENDING_HOOK_TASKS.discard)

    if response.status_code < 400:
        try:
            payload = response.json()
        except Exception:
            payload = {}
        usage = pricing._extract_usage(api, payload)
        cost = pricing._price(api, usage)
        event = {
            "api": api,
            "stage": stage,
            "mode": mode,
            "job_id": job_id,
            "model": model,
            "input_tokens": int(usage.get("prompt_tokens", 0)),
            "output_tokens": int(usage.get("completion_tokens", 0)),
            "cost_usd": cost,
            "latency_ms": latency_ms,
        }
        cost_task = asyncio.create_task(pricing.insert_cost_event(event))
        _PENDING_HOOK_TASKS.add(cost_task)
        cost_task.add_done_callback(_PENDING_HOOK_TASKS.discard)
        await asyncio.sleep(0)

    return response
