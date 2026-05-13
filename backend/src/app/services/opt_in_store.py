from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime

from app.api.schemas.report import ReportResponse


@dataclass(frozen=True)
class PendingOptIn:
    job_id: str
    cache_key: str
    clean_report: ReportResponse
    parties: dict[str, str]
    expires_at: datetime


class OptInStore:
    def __init__(self) -> None:
        self._entries: dict[str, PendingOptIn] = {}
        self._lock = asyncio.Lock()

    async def put(self, entry: PendingOptIn) -> None:
        async with self._lock:
            self._entries[entry.job_id] = entry

    async def get(self, job_id: str) -> PendingOptIn | None:
        async with self._lock:
            return self._entries.get(job_id)

    async def pop(self, job_id: str) -> PendingOptIn | None:
        async with self._lock:
            return self._entries.pop(job_id, None)

    async def expired_ids(self, now: datetime) -> list[str]:
        async with self._lock:
            return [jid for jid, e in self._entries.items() if e.expires_at <= now]
