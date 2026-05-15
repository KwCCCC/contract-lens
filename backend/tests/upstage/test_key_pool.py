from __future__ import annotations

import asyncio
import time

import httpx
import pytest

from app.config import get_settings
from app.upstage import client as client_module
from app.upstage import key_pool as key_pool_module
from app.upstage.client import _upstage_call
from app.upstage.key_pool import KeyPool, _KeyState, get_key_pool


def _pool(keys: list[str], **kwargs: float) -> KeyPool:
    return KeyPool(
        keys=[_KeyState(key=k) for k in keys],
        cooldown_sec=kwargs.get("cooldown_sec", 30.0),
        auth_cooldown_sec=kwargs.get("auth_cooldown_sec", 3600.0),
    )


@pytest.mark.asyncio
async def test_acquire_releases_in_flight() -> None:
    pool = _pool(["a", "b"])
    async with pool.acquire() as key:
        assert key in ("a", "b")
        snapshot = pool.snapshot()
        assert sum(int(s["in_flight"]) for s in snapshot) == 1
    snapshot = pool.snapshot()
    assert sum(int(s["in_flight"]) for s in snapshot) == 0


@pytest.mark.asyncio
async def test_least_in_flight_picks_idle_key() -> None:
    pool = _pool(["a", "b"])
    pool.keys[0].in_flight = 3
    async with pool.acquire() as key:
        assert key == "b"


@pytest.mark.asyncio
async def test_rate_limit_marks_cooldown_and_picks_other_key() -> None:
    pool = _pool(["a", "b"], cooldown_sec=10.0)
    await pool.mark_rate_limited("a", None)
    async with pool.acquire() as key:
        assert key == "b"


@pytest.mark.asyncio
async def test_rate_limit_respects_retry_after() -> None:
    pool = _pool(["a"], cooldown_sec=10.0)
    await pool.mark_rate_limited("a", 0.05)
    started = time.monotonic()
    async with pool.acquire() as key:
        assert key == "a"
    elapsed = time.monotonic() - started
    assert 0.04 <= elapsed < 0.5


@pytest.mark.asyncio
async def test_auth_error_long_cooldown() -> None:
    pool = _pool(["a", "b"], auth_cooldown_sec=60.0)
    await pool.mark_auth_error("a")
    state_a = next(s for s in pool.keys if s.key == "a")
    assert state_a.cooldown_until - time.monotonic() > 30.0


@pytest.mark.asyncio
async def test_upstage_call_429_failover_to_next_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    keys_used: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        auth = request.headers.get("authorization", "")
        token = auth.removeprefix("Bearer ")
        keys_used.append(token)
        if token == "key1":
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(
            200,
            json={
                "usage": {"prompt_tokens": 1, "completion_tokens": 1},
                "choices": [{"message": {"content": "ok"}}],
            },
        )

    pool = _pool(["key1", "key2"], cooldown_sec=10.0)
    monkeypatch.setattr(key_pool_module, "_pool", pool)
    monkeypatch.setattr(client_module, "_global_transport", httpx.MockTransport(handler))

    response = await _upstage_call(
        "chat",
        json_body={"messages": []},
        max_attempts=3,
        backoff_base=0.0,
        record_cost=False,
    )
    assert response.status_code == 200
    assert "key1" in keys_used
    assert "key2" in keys_used


@pytest.mark.asyncio
async def test_get_key_pool_from_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("UPSTAGE_API_KEYS", "k1, k2, k3")
    get_settings.cache_clear()
    key_pool_module.reset_key_pool()
    try:
        pool = get_key_pool()
        assert pool.size() == 3
    finally:
        get_settings.cache_clear()
        key_pool_module.reset_key_pool()


@pytest.mark.asyncio
async def test_pool_falls_back_to_single_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("UPSTAGE_API_KEYS", "")
    monkeypatch.setenv("UPSTAGE_API_KEY", "only")
    get_settings.cache_clear()
    key_pool_module.reset_key_pool()
    try:
        pool = get_key_pool()
        assert pool.size() == 1
        assert pool.keys[0].key == "only"
    finally:
        get_settings.cache_clear()
        key_pool_module.reset_key_pool()


@pytest.mark.asyncio
async def test_concurrent_acquires_distribute_load() -> None:
    pool = _pool(["a", "b", "c"])

    seen: list[str] = []

    async def worker() -> None:
        async with pool.acquire() as key:
            seen.append(key)
            await asyncio.sleep(0.01)

    await asyncio.gather(*(worker() for _ in range(9)))
    assert set(seen) == {"a", "b", "c"}
