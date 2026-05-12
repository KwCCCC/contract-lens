---
name: T2-04-sse-pubsub
layer: 2
spec_refs: [spec-8 D-2]
depends_on: [T2-02-sse-events-models]
status: todo
---

# T2-04 — SSE in-memory pub/sub + EOF sentinel + seq dedup

**Goal:** `sse/pubsub.py` 에 `dict[job_id, list[asyncio.Queue]]` 기반 pub/sub + `subscribe_before_read` 보장 + seq dedup (구독자 측 last_seq 추적) + `QueueFull` 시 EOF sentinel publish + `unsubscribe` 시 자동 cleanup.

## Files

- Create: `backend/src/app/sse/pubsub.py`
- Create: `backend/tests/sse/test_pubsub.py`

## Acceptance test

```python
# tests/sse/test_pubsub.py
import asyncio
import pytest
from app.sse.pubsub import SSEBroker, EOF_SENTINEL
from app.sse.events import StageEnter

@pytest.mark.asyncio
async def test_subscribe_then_publish_receives():
    b = SSEBroker()
    queue = await b.subscribe("j-1")
    await b.publish("j-1", StageEnter(event="stage", job_id="j-1", seq=1, stage="parsing"))
    evt = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert evt.seq == 1

@pytest.mark.asyncio
async def test_seq_dedup_on_consumer_side():
    b = SSEBroker()
    queue = await b.subscribe("j-2")
    e1 = StageEnter(event="stage", job_id="j-2", seq=1, stage="parsing")
    await b.publish("j-2", e1)
    await b.publish("j-2", e1)  # 동일 seq 재발행
    received = []
    received.append(await queue.get())
    try:
        received.append(await asyncio.wait_for(queue.get(), timeout=0.1))
    except asyncio.TimeoutError:
        pass
    # consumer 측 dedup (broker 가 seq tracking)
    assert len([r for r in received if r is not EOF_SENTINEL]) == 1

@pytest.mark.asyncio
async def test_queue_full_force_disconnect_via_eof():
    b = SSEBroker(max_queue=2)
    queue = await b.subscribe("j-3")
    for i in range(10):
        await b.publish("j-3", StageEnter(event="stage", job_id="j-3", seq=i, stage="parsing"))
    found_eof = False
    for _ in range(10):
        try:
            item = await asyncio.wait_for(queue.get(), timeout=0.1)
            if item is EOF_SENTINEL:
                found_eof = True
                break
        except asyncio.TimeoutError:
            break
    assert found_eof

@pytest.mark.asyncio
async def test_unsubscribe_cleans_dict():
    b = SSEBroker()
    q = await b.subscribe("j-4")
    await b.unsubscribe("j-4", q)
    assert b.subscriber_count("j-4") == 0

@pytest.mark.asyncio
async def test_multi_subscriber_fan_out():
    b = SSEBroker()
    q1 = await b.subscribe("j-5")
    q2 = await b.subscribe("j-5")
    await b.publish("j-5", StageEnter(event="stage", job_id="j-5", seq=1, stage="parsing"))
    e1 = await asyncio.wait_for(q1.get(), timeout=1.0)
    e2 = await asyncio.wait_for(q2.get(), timeout=1.0)
    assert e1.seq == e2.seq == 1
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: race condition 0 (subscribe-before-read)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-8 D-2 의 QueueFull → EOF sentinel → force-disconnect 정합 — DB 측 jobs 상태 변경 없음 (broker 가 DB 미접근, 분리 확인)

## Implementation pointer

- spec-8 D-2: in-memory `dict[job_id, list[asyncio.Queue]]` + QueueFull → `EOF_SENTINEL` (모듈 전역 `object()`) put_nowait → 구독자 측에서 sentinel 감지 시 연결 종료
- publish 트랜잭션: DB-first commit → broker.publish (호출자 책임, broker 는 순수 in-memory)
- subscribe 는 즉시 비어있는 Queue 반환 → catch-up 은 호출자가 DB 에서 직접 fetch + 그 후 subscribe 시작 (race-free)
- max_queue 기본값 100 — overflow 시 sentinel + 해당 큐 제거
