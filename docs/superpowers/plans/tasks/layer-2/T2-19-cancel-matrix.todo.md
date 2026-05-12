---
name: T2-19-cancel-matrix
layer: 2
spec_refs: [spec-8 §4.3, spec-10 Q3]
depends_on: [T2-05-stage-machine]
status: todo
---

# T2-19 — cancel helper (404 / 409 / 200 matrix)

**Goal:** `pipeline/runner.py` 의 `cancel_job(job_id, session, task_manager) -> CancelResult` — Layer 3 endpoint 가 직접 호출하는 helper. unknown → CancelResult(status="not_found"), queued/running → cancelled + task.cancel(), done/failed/cancelled → CancelResult(status="conflict").

## Files

- Modify: `backend/src/app/pipeline/runner.py`
- Create: `backend/tests/pipeline/test_cancel_matrix.py`

## Acceptance test

```python
# tests/pipeline/test_cancel_matrix.py
import asyncio
import pytest
from app.pipeline.runner import cancel_job, CancelResult

@pytest.mark.asyncio
async def test_unknown_job_returns_not_found(session, task_manager):
    r = cancel_job("missing-id", session, task_manager)
    assert r.status == "not_found"

@pytest.mark.asyncio
async def test_queued_job_cancels(session, task_manager):
    job_id = _insert_job(session, status="queued")
    r = cancel_job(job_id, session, task_manager)
    assert r.status == "cancelled"
    assert _get_job(session, job_id).status == "cancelled"

@pytest.mark.asyncio
async def test_running_job_cancels_task(session, task_manager):
    job_id = _insert_job(session, status="running")
    async def long():
        await asyncio.sleep(10)
    task = asyncio.create_task(long())
    task_manager.register(job_id, task)
    r = cancel_job(job_id, session, task_manager)
    assert r.status == "cancelled"
    with pytest.raises(asyncio.CancelledError):
        await task

@pytest.mark.asyncio
async def test_done_job_returns_conflict(session, task_manager):
    job_id = _insert_job(session, status="done")
    r = cancel_job(job_id, session, task_manager)
    assert r.status == "conflict"

@pytest.mark.asyncio
async def test_failed_job_returns_conflict(session, task_manager):
    job_id = _insert_job(session, status="failed")
    r = cancel_job(job_id, session, task_manager)
    assert r.status == "conflict"

@pytest.mark.asyncio
async def test_cancelled_job_returns_conflict(session, task_manager):
    job_id = _insert_job(session, status="cancelled")
    r = cancel_job(job_id, session, task_manager)
    assert r.status == "conflict"
```

## DoD

- [ ] G-1: 6 test 통과 (matrix 5 status × 1 unknown = 6)
- [ ] G-2: task.cancel() 호출 검증 (running case)
- [ ] G-3: mypy strict + ruff clean. `CancelResult = dataclass { status: Literal["not_found","cancelled","conflict"] }`
- [ ] G-4: spec-8 §4.3 의 5 종료 분기 1:1 매핑 — Layer 3 endpoint 가 status → HTTP code (cancelled→200, not_found→404, conflict→409) 매핑

## Implementation pointer

- spec-8 §4.3: cancel 조건 = `status IN ('queued','running')`
- spec-10 Q3: 404 / 409 매트릭스
- 흐름: (1) DB SELECT (없으면 not_found) (2) `_mark_cancelled` rowcount → 0 이면 conflict (3) rowcount=1 + task_manager 에 task 있으면 task.cancel()
- task.cancel() 후 await 하지 않음 (Layer 3 가 200 즉시 반환, 백그라운드에서 task 정리)
