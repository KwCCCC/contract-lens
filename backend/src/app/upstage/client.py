from __future__ import annotations

import asyncio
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


CostHook = Callable[..., Coroutine[Any, Any, None]]
_COST_HOOK: CostHook | None = None
_PENDING_HOOK_TASKS: set[asyncio.Task[None]] = set()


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
    client: UpstageClient,
    url: str,
    method: str = "POST",
    **kwargs: Any,
) -> httpx.Response:
    sem = SEMAPHORE_TABLE[api]
    async with sem:
        response = await client.request(method, url, **kwargs)
        hook = _COST_HOOK
        if hook is not None:
            task = asyncio.create_task(
                hook(
                    api=api,
                    stage=stage,
                    mode=mode,
                    job_id=job_id,
                    response=response,
                )
            )
            _PENDING_HOOK_TASKS.add(task)
            task.add_done_callback(_PENDING_HOOK_TASKS.discard)
        return response
