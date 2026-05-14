from __future__ import annotations

import asyncio
import contextlib
import logging
from typing import Any, Final

from app.sse.events import SseEvent

logger = logging.getLogger(__name__)

_EOF_SENTINEL: Final[object] = object()


class SsePublisher:
    def __init__(self, max_queue: int = 128) -> None:
        self._subscribers: dict[str, list[asyncio.Queue[Any]]] = {}
        self._history: dict[str, list[SseEvent]] = {}
        self._lock = asyncio.Lock()
        self._max_queue = max_queue

    async def subscribe(self, job_id: str) -> asyncio.Queue[Any]:
        async with self._lock:
            queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=self._max_queue)
            self._subscribers.setdefault(job_id, []).append(queue)
            return queue

    async def unsubscribe(self, job_id: str, queue: asyncio.Queue[Any]) -> None:
        async with self._lock:
            subs = self._subscribers.get(job_id, [])
            if queue in subs:
                subs.remove(queue)
            if not subs:
                self._subscribers.pop(job_id, None)

    async def get_history(self, job_id: str) -> list[SseEvent]:
        async with self._lock:
            return list(self._history.get(job_id, []))

    async def publish(self, job_id: str, event: SseEvent) -> None:
        async with self._lock:
            self._history.setdefault(job_id, []).append(event)
            queues = list(self._subscribers.get(job_id, []))
        for queue in queues:
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                # slow subscriber — drain + EOF sentinel 로 force-disconnect 가 도달하도록 보강
                # (spec-8 §3.1 의 force-disconnect 의도. silently suppress 시 EOF 미도달 → subscriber hang)
                logger.warning(
                    "sse queue full, force-disconnecting subscriber",
                    extra={"job_id": job_id},
                )
                while not queue.empty():
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        break
                with contextlib.suppress(asyncio.QueueFull):
                    queue.put_nowait(_EOF_SENTINEL)

    async def close(self, job_id: str) -> None:
        async with self._lock:
            queues = list(self._subscribers.get(job_id, []))
            self._history.pop(job_id, None)
        for queue in queues:
            with contextlib.suppress(asyncio.QueueFull):
                queue.put_nowait(_EOF_SENTINEL)

    def subscriber_count(self, job_id: str) -> int:
        return len(self._subscribers.get(job_id, []))
