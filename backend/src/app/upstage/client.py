from __future__ import annotations

import asyncio
import logging
import time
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
from app.upstage.key_pool import get_key_pool

logger = logging.getLogger(__name__)

UPSTAGE_API_BASE = "https://api.upstage.ai"
DEFAULT_TIMEOUT_SEC = 30.0
DEFAULT_MAX_ATTEMPTS = 4
DEFAULT_BACKOFF_BASE_SEC = 2.0


@dataclass
class RetryConfig:
    max_attempts: int = 2
    wait_seconds: float = 5.0
    jitter: float = 2.0


def _build_semaphore_table() -> dict[str, asyncio.Semaphore]:
    settings = get_settings()
    return {
        "parse": asyncio.Semaphore(settings.upstage_parse_cap),
        "extract": asyncio.Semaphore(settings.upstage_extract_cap),
        "chat": asyncio.Semaphore(settings.upstage_chat_cap),
        "embed": asyncio.Semaphore(settings.upstage_embed_cap),
    }


SEMAPHORE_TABLE: dict[str, asyncio.Semaphore] = _build_semaphore_table()

_API_URL: dict[str, str] = {
    "parse": "/v1/document-digitization",
    "extract": "/v1/information-extraction",
    "chat": "/v1/chat/completions",
    "embed": "/v1/embeddings",
}


_global_transport: httpx.AsyncBaseTransport | None = None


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


def _parse_retry_after(value: str | None) -> float | None:
    if not value:
        return None
    try:
        v = float(value)
        return v if v >= 0 else None
    except ValueError:
        return None


async def _upstage_call(
    api: str,
    *,
    method: str = "POST",
    json_body: dict[str, Any] | None = None,
    files: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
    timeout: float | None = None,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    backoff_base: float = DEFAULT_BACKOFF_BASE_SEC,
    cost_stage: str | None = None,
    cost_model: str = "",
    cost_job_id: str | None = None,
    cost_mode: str = "live",
    record_cost: bool = True,
    base_url: str = UPSTAGE_API_BASE,
    extra_headers: dict[str, str] | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> httpx.Response:
    """단일 진입점: KeyPool 에서 키 잡고 httpx 호출. 429/auth 시 다른 키로 재시도.

    parse: files+data, 그 외: json_body. cost_stage 가 주어지면 성공 시 pricing 기록.
    """
    if api not in _API_URL:
        raise ValueError(f"unknown api: {api}")

    url = _API_URL[api]
    sem = SEMAPHORE_TABLE[api]
    timeout_sec = timeout if timeout is not None else DEFAULT_TIMEOUT_SEC
    pool = get_key_pool()
    actual_transport = transport if transport is not None else _global_transport

    last_response: httpx.Response | None = None
    last_error: Exception | None = None

    request_kwargs: dict[str, Any] = {}
    if json_body is not None:
        request_kwargs["json"] = json_body
    if files is not None:
        request_kwargs["files"] = files
    if data is not None:
        request_kwargs["data"] = data

    for attempt in range(1, max_attempts + 1):
        started = time.monotonic()
        used_key: str = ""
        response: httpx.Response | None = None
        try:
            async with sem, pool.acquire() as key:
                used_key = key
                headers = {"Authorization": f"Bearer {key}"}
                if json_body is not None:
                    headers["Content-Type"] = "application/json"
                if extra_headers:
                    headers.update(extra_headers)
                async with httpx.AsyncClient(
                    base_url=base_url,
                    headers=headers,
                    timeout=httpx.Timeout(timeout_sec),
                    transport=actual_transport,
                ) as client:
                    response = await client.request(method, url, **request_kwargs)
        except (httpx.TimeoutException, httpx.ConnectError) as e:
            last_error = e
            if attempt >= max_attempts:
                raise
            await asyncio.sleep(backoff_base * (2 ** (attempt - 1)))
            continue

        assert response is not None
        status = response.status_code

        if status == 429:
            retry_after = _parse_retry_after(response.headers.get("Retry-After"))
            await pool.mark_rate_limited(used_key, retry_after)
            last_response = response
            if attempt >= max_attempts:
                response.raise_for_status()
                return response
            backoff = retry_after if retry_after is not None else backoff_base * (2 ** (attempt - 1))
            logger.warning("upstage %s 429 attempt=%d backoff=%.1fs", api, attempt, backoff)
            await asyncio.sleep(backoff)
            continue

        if status in (401, 403):
            await pool.mark_auth_error(used_key)
            last_response = response
            logger.warning("upstage %s auth %d on key ...%s", api, status, used_key[-6:])
            if attempt >= max_attempts or pool.size() <= 1:
                response.raise_for_status()
                return response
            continue

        if status >= 500:
            last_response = response
            if attempt >= max_attempts:
                response.raise_for_status()
                return response
            await asyncio.sleep(backoff_base * (2 ** (attempt - 1)))
            continue

        if status >= 400:
            response.raise_for_status()
            return response

        if record_cost and cost_stage is not None:
            try:
                payload = response.json()
            except Exception:
                payload = {}
            latency_ms = int((time.monotonic() - started) * 1000)
            await pricing.record_cost(
                api,
                stage=cost_stage,
                response_json=payload,
                latency_ms=latency_ms,
                mode=cost_mode,
                job_id=cost_job_id,
                model=cost_model,
            )
        return response

    if last_response is not None:
        last_response.raise_for_status()
        return last_response
    assert last_error is not None
    raise last_error
