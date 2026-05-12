---
name: T3-07-sse-handler
layer: 3
spec_refs: [spec-10 §6.2, spec-8 §3.2]
depends_on: [T2-04-pubsub-broker, T2-05-stage-event-store]
status: todo
---

# T3-07 — GET /api/v1/jobs/{id}/events (SSE)

**Goal:** sse-starlette 기반 SSE handler. (1) pre-router 검증 (jobs 부재 → 404), (2) `pubsub.subscribe` 큐 등록 후 catch-up (DB 의 미수신 stage event 송신), (3) 실시간 큐 read, (4) done 또는 failed/cancelled 시 EOF sentinel + 종료, (5) proxy 호환 헤더.

## Files

- Create: `backend/src/app/sse/__init__.py`, `backend/src/app/sse/handler.py`
- Create: `backend/tests/sse/__init__.py`, `backend/tests/sse/test_sse_handler.py`

## Acceptance test

```python
# tests/sse/test_sse_handler.py
import pytest, asyncio
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_sse_404_unknown_job():
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/jobs/unknown-id/events", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 404

@pytest.mark.asyncio
async def test_sse_catchup_replays_missed_stages(seeded_running_job):
    job_id = seeded_running_job["job_id"]  # already had 'parsing','classifying' persisted
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        async with c.stream("GET", f"/api/v1/jobs/{job_id}/events", headers={"origin": "http://localhost:3000"}) as r:
            seen = []
            async for line in r.aiter_lines():
                if line.startswith("data:"):
                    seen.append(line)
                if len(seen) >= 2:
                    break
    assert any("parsing" in s for s in seen)
    assert any("classifying" in s for s in seen)

@pytest.mark.asyncio
async def test_sse_done_sentinel_closes(running_job_about_to_done):
    job_id = running_job_about_to_done["job_id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        async with c.stream("GET", f"/api/v1/jobs/{job_id}/events", headers={"origin": "http://localhost:3000"}) as r:
            assert r.headers.get("x-accel-buffering") == "no"
            tail = []
            async for line in r.aiter_lines():
                tail.append(line)
                if "event: done" in line or "[DONE]" in line:
                    break
            assert any("done" in t for t in tail)
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: pubsub broker (T2-04) + StageEventStore (T2-05) 통합. catch-up race 안전판 (subscribe 후 DB 재조회 → dedupe by seq) 검증
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-10 §6.2 의 SSE event format (`event:` + `data:`) 준수, spec-8 §3.2 의 race 안전판 (subscribe → DB scan → dedupe seq) 구현 확인

## Implementation pointer

- spec-10 §6.2: SSE Content-Type=`text/event-stream`, `X-Accel-Buffering: no`, `Cache-Control: no-cache`
- spec-8 §3.2 race 안전판:
  1. subscribe queue 먼저 등록 (이후 publish 모두 큐에 들어옴)
  2. DB 에서 현재까지 persisted event 조회 → 송신
  3. 큐에서 read → 단, seq 기반 dedupe (이미 송신한 seq skip)
- EOF sentinel: 마지막 stage = `done` 또는 fatal failure → `event: done\ndata: {"final": true}\n\n` 송신 후 종료
- sse-starlette `EventSourceResponse(generator())`
- pre-router 404: `jobs.get(job_id)` 가 None → `HTTPException(404)` (T3-02 가 ProblemDetails wrap)
