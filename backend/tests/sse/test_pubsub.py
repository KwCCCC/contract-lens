from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from app.models.job import JobStage
from app.sse.events import StageEvent
from app.sse.pubsub import _EOF_SENTINEL, SsePublisher


def _stage_event(seq: int) -> StageEvent:
    return StageEvent(
        type="stage",
        seq=seq,
        stage=JobStage.PARSING,
        stage_label="표·조항 구조 인식 중",
        started_at=datetime(2026, 5, 13, 12, 0, 0, tzinfo=UTC),
    )


@pytest.mark.asyncio
async def test_subscribe_then_publish_receives() -> None:
    p = SsePublisher()
    queue = await p.subscribe("j-1")
    await p.publish("j-1", _stage_event(1))
    evt = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert isinstance(evt, StageEvent)
    assert evt.seq == 1


@pytest.mark.asyncio
async def test_publish_delivers_twice_no_broker_dedup() -> None:
    p = SsePublisher()
    queue = await p.subscribe("j-2")
    e = _stage_event(1)
    await p.publish("j-2", e)
    await p.publish("j-2", e)
    first = await asyncio.wait_for(queue.get(), timeout=0.5)
    second = await asyncio.wait_for(queue.get(), timeout=0.5)
    assert first.seq == 1
    assert second.seq == 1


@pytest.mark.asyncio
async def test_queue_full_force_disconnect_via_eof() -> None:
    p = SsePublisher(max_queue=2)
    queue = await p.subscribe("j-3")
    for i in range(10):
        await p.publish("j-3", _stage_event(i))
    found_eof = False
    for _ in range(20):
        try:
            item = await asyncio.wait_for(queue.get(), timeout=0.1)
        except TimeoutError:
            break
        if item is _EOF_SENTINEL:
            found_eof = True
            break
    assert found_eof


@pytest.mark.asyncio
async def test_unsubscribe_cleans_dict() -> None:
    p = SsePublisher()
    q = await p.subscribe("j-4")
    assert p.subscriber_count("j-4") == 1
    await p.unsubscribe("j-4", q)
    assert p.subscriber_count("j-4") == 0


@pytest.mark.asyncio
async def test_multi_subscriber_fan_out() -> None:
    p = SsePublisher()
    q1 = await p.subscribe("j-5")
    q2 = await p.subscribe("j-5")
    await p.publish("j-5", _stage_event(1))
    e1 = await asyncio.wait_for(q1.get(), timeout=1.0)
    e2 = await asyncio.wait_for(q2.get(), timeout=1.0)
    assert e1.seq == 1
    assert e2.seq == 1


@pytest.mark.asyncio
async def test_close_pushes_eof_to_all() -> None:
    p = SsePublisher()
    q1 = await p.subscribe("j-6")
    q2 = await p.subscribe("j-6")
    await p.close("j-6")
    item1 = await asyncio.wait_for(q1.get(), timeout=0.5)
    item2 = await asyncio.wait_for(q2.get(), timeout=0.5)
    assert item1 is _EOF_SENTINEL
    assert item2 is _EOF_SENTINEL


@pytest.mark.asyncio
async def test_history_accumulates_published_events() -> None:
    p = SsePublisher()
    await p.publish("j-h", _stage_event(1))
    await p.publish("j-h", _stage_event(2))
    history = await p.get_history("j-h")
    assert [e.seq for e in history] == [1, 2]


@pytest.mark.asyncio
async def test_history_replayable_by_late_subscriber() -> None:
    p = SsePublisher()
    await p.publish("j-late", _stage_event(1))
    await p.publish("j-late", _stage_event(2))
    # 늦게 구독해도 history 로 과거 event 를 받을 수 있어야 한다
    await p.subscribe("j-late")
    history = await p.get_history("j-late")
    assert [e.seq for e in history] == [1, 2]


@pytest.mark.asyncio
async def test_close_clears_history() -> None:
    p = SsePublisher()
    await p.publish("j-hc", _stage_event(1))
    await p.close("j-hc")
    assert await p.get_history("j-hc") == []
