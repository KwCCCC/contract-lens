from collections.abc import Awaitable, Callable
from typing import Any

import pytest

from app.services.multiagent.sse import MultiAgentBroadcaster


def _async_seq(start: int = 0) -> Callable[[], Awaitable[int]]:
    counter = {"n": start}

    async def factory() -> int:
        counter["n"] += 1
        return counter["n"]

    return factory


class _FakePublisher:
    def __init__(self) -> None:
        self.events: list[tuple[str, Any]] = []

    async def publish(self, job_id: str, event: Any) -> None:
        self.events.append((job_id, event))


@pytest.mark.asyncio
async def test_broadcaster_emits_agent_started() -> None:
    pub = _FakePublisher()
    bc = MultiAgentBroadcaster(publisher=pub, job_id="job_1", seq_factory=_async_seq(9))
    await bc.agent_started(cell_id="c1", agent_id="a")
    assert pub.events[0][1].type == "agent_started"
    assert pub.events[0][1].seq == 10


@pytest.mark.asyncio
async def test_broadcaster_emits_subtask_progress() -> None:
    pub = _FakePublisher()
    bc = MultiAgentBroadcaster(publisher=pub, job_id="job_1", seq_factory=_async_seq(19))
    await bc.agent_subtask_progress(cell_id="c1", agent_id="verifier", subtask_id="validate_cases", current=2, total=3)
    assert pub.events[0][1].current == 2
