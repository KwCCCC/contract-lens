from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

from app.config import get_settings, resolved_upstage_keys


@dataclass
class _KeyState:
    key: str
    in_flight: int = 0
    cooldown_until: float = 0.0


@dataclass
class KeyPool:
    keys: list[_KeyState] = field(default_factory=list)
    cooldown_sec: float = 30.0
    auth_cooldown_sec: float = 3600.0
    _cv: asyncio.Condition = field(default_factory=asyncio.Condition)

    @classmethod
    def from_settings(cls) -> KeyPool:
        settings = get_settings()
        keys = resolved_upstage_keys()
        if not keys:
            raise RuntimeError("UPSTAGE_API_KEY / UPSTAGE_API_KEYS 둘 다 비어있음")
        return cls(
            keys=[_KeyState(key=k) for k in keys],
            cooldown_sec=settings.upstage_key_cooldown_sec,
            auth_cooldown_sec=settings.upstage_key_auth_cooldown_sec,
        )

    def _pick_available(self) -> _KeyState | None:
        now = time.monotonic()
        candidates = [s for s in self.keys if s.cooldown_until <= now]
        if not candidates:
            return None
        return min(candidates, key=lambda s: (s.in_flight, s.cooldown_until))

    def _next_cooldown_release(self) -> float:
        now = time.monotonic()
        future = [s.cooldown_until - now for s in self.keys if s.cooldown_until > now]
        return max(0.0, min(future)) if future else 0.0

    @asynccontextmanager
    async def acquire(self) -> AsyncIterator[str]:
        async with self._cv:
            while True:
                state = self._pick_available()
                if state is not None:
                    state.in_flight += 1
                    break
                wait = self._next_cooldown_release()
                if wait <= 0:
                    wait = 0.1
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(self._cv.wait(), timeout=wait)
        try:
            yield state.key
        finally:
            async with self._cv:
                state.in_flight = max(0, state.in_flight - 1)
                self._cv.notify_all()

    async def mark_rate_limited(self, key: str, retry_after_sec: float | None) -> None:
        delay = retry_after_sec if retry_after_sec and retry_after_sec > 0 else self.cooldown_sec
        await self._mark_cooldown(key, delay)

    async def mark_auth_error(self, key: str) -> None:
        await self._mark_cooldown(key, self.auth_cooldown_sec)

    async def _mark_cooldown(self, key: str, delay: float) -> None:
        async with self._cv:
            for s in self.keys:
                if s.key == key:
                    s.cooldown_until = max(s.cooldown_until, time.monotonic() + delay)
                    break
            self._cv.notify_all()

    def size(self) -> int:
        return len(self.keys)

    def snapshot(self) -> list[dict[str, float | int | str]]:
        now = time.monotonic()
        return [
            {
                "key_suffix": s.key[-6:] if len(s.key) >= 6 else s.key,
                "in_flight": s.in_flight,
                "cooldown_remaining_sec": max(0.0, s.cooldown_until - now),
            }
            for s in self.keys
        ]


_pool: KeyPool | None = None


def get_key_pool() -> KeyPool:
    global _pool
    if _pool is None:
        _pool = KeyPool.from_settings()
    return _pool


def reset_key_pool() -> None:
    global _pool
    _pool = None
