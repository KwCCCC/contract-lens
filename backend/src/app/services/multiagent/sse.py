from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any, Literal, Protocol

from app.sse.events import (
    AgentDoneEvent,
    AgentMessageEvent,
    AgentRewriteEvent,
    AgentStartedEvent,
    AgentSubtaskDoneEvent,
    AgentSubtaskProgressEvent,
    AgentSubtaskStartedEvent,
    AgentVerdictEvent,
)


class _Publisher(Protocol):
    async def publish(self, job_id: str, event: Any) -> None: ...


AgentId = Literal["a", "b", "judge", "verifier"]


class MultiAgentBroadcaster:
    def __init__(self, *, publisher: _Publisher, job_id: str, seq_factory: Callable[[], Awaitable[int]]) -> None:
        self._pub = publisher
        self._job_id = job_id
        self._seq = seq_factory

    async def agent_started(self, *, cell_id: str, agent_id: AgentId) -> None:
        await self._pub.publish(self._job_id, AgentStartedEvent(
            seq=await self._seq(), cell_id=cell_id, agent_id=agent_id, started_at=datetime.now(UTC),
        ))

    async def agent_subtask_started(self, *, cell_id: str, agent_id: AgentId, subtask_id: str, label: str, total: int | None = None) -> None:
        await self._pub.publish(self._job_id, AgentSubtaskStartedEvent(
            seq=await self._seq(), cell_id=cell_id, agent_id=agent_id,
            subtask_id=subtask_id, label=label, total=total,
        ))

    async def agent_subtask_progress(self, *, cell_id: str, agent_id: AgentId, subtask_id: str, current: int, total: int) -> None:
        await self._pub.publish(self._job_id, AgentSubtaskProgressEvent(
            seq=await self._seq(), cell_id=cell_id, agent_id=agent_id,
            subtask_id=subtask_id, current=current, total=total,
        ))

    async def agent_subtask_done(self, *, cell_id: str, agent_id: AgentId, subtask_id: str, duration_ms: int) -> None:
        await self._pub.publish(self._job_id, AgentSubtaskDoneEvent(
            seq=await self._seq(), cell_id=cell_id, agent_id=agent_id,
            subtask_id=subtask_id, duration_ms=duration_ms,
        ))

    async def agent_message(self, *, cell_id: str, agent_id: AgentId, body: dict[str, Any]) -> None:
        await self._pub.publish(self._job_id, AgentMessageEvent(
            seq=await self._seq(), cell_id=cell_id, agent_id=agent_id,
            body=body, ts=datetime.now(UTC),
        ))

    async def agent_done(self, *, cell_id: str, agent_id: AgentId, duration_ms: int, status: Literal["ok", "failed"]) -> None:
        await self._pub.publish(self._job_id, AgentDoneEvent(
            seq=await self._seq(), cell_id=cell_id, agent_id=agent_id,
            duration_ms=duration_ms, status=status,
        ))

    async def agent_verdict(self, *, cell_id: str, verdict: Literal["pass", "rewrite", "fail"], flags: list[str]) -> None:
        await self._pub.publish(self._job_id, AgentVerdictEvent(
            seq=await self._seq(), cell_id=cell_id, verdict=verdict, flags=flags,
        ))

    async def agent_rewrite_started(self, *, cell_id: str, attempt: int) -> None:
        await self._pub.publish(self._job_id, AgentRewriteEvent(
            seq=await self._seq(), cell_id=cell_id, attempt=attempt,
        ))
