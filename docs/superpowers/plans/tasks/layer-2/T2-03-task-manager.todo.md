---
name: T2-03-task-manager
layer: 2
spec_refs: [spec-8 D-3, spec-14 D-3]
depends_on: [T0-09-app-factory]
status: todo
---

# T2-03 — TaskManager (asyncio.Task strong ref + cancel + SIGTERM grace)

**Goal:** `pipeline/task_manager.py` 에 `dict[job_id, asyncio.Task]` strong ref + done callback (자동 dict 제거) + `cancel(job_id)` = `task.cancel()` + SIGTERM 시 5s grace + `.size()` read-only.

## Files

- Create: `backend/src/app/pipeline/__init__.py`, `backend/src/app/pipeline/task_manager.py`
- Create: `backend/tests/pipeline/__init__.py`, `backend/tests/pipeline/test_task_manager.py`

## Acceptance test

```python
# tests/pipeline/test_task_manager.py
import asyncio
import pytest
from app.pipeline.task_manager import TaskManager

@pytest.mark.asyncio
async def test_register_and_done_callback_removes():
    tm = TaskManager()
    async def noop():
        await asyncio.sleep(0)
    task = asyncio.create_task(noop())
    tm.register("j-1", task)
    assert tm.size() == 1
    await task
    await asyncio.sleep(0)
    assert tm.size() == 0

@pytest.mark.asyncio
async def test_cancel_running_task():
    tm = TaskManager()
    started = asyncio.Event()
    async def long():
        started.set()
        await asyncio.sleep(10)
    task = asyncio.create_task(long())
    tm.register("j-2", task)
    await started.wait()
    cancelled = tm.cancel("j-2")
    assert cancelled is True
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.sleep(0)
    assert tm.size() == 0

@pytest.mark.asyncio
async def test_cancel_unknown_returns_false():
    tm = TaskManager()
    assert tm.cancel("unknown") is False

@pytest.mark.asyncio
async def test_shutdown_grace_period():
    tm = TaskManager()
    async def quick():
        await asyncio.sleep(0.05)
    task = asyncio.create_task(quick())
    tm.register("j-3", task)
    await tm.shutdown(grace_seconds=5.0)
    assert tm.size() == 0

@pytest.mark.asyncio
async def test_shutdown_force_cancels_after_grace():
    tm = TaskManager()
    async def long():
        await asyncio.sleep(10)
    task = asyncio.create_task(long())
    tm.register("j-4", task)
    await tm.shutdown(grace_seconds=0.1)
    assert task.cancelled() or task.done()
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: pytest-asyncio 정합
- [ ] G-3: mypy strict + ruff clean. `_tasks: dict[str, asyncio.Task[Any]]`
- [ ] G-4: spec-8 D-3 의 SIGTERM 5s grace + strong ref 보존 (GC 방지) — 코드 주석 1줄로 WHY 명시

## Implementation pointer

- spec-8 D-3: strong ref dict — `asyncio.create_task` 만으로는 약참조라 GC 위험. 명시적 dict 가 GC 막음.
- spec-14 D-3: shutdown 시 grace 후 cancel
- done callback: `task.add_done_callback(lambda t: self._tasks.pop(job_id, None))`
- cancel: `task.cancel()` 후 await 하지 않음 (호출자가 await)
- shutdown: `await asyncio.wait_for(asyncio.gather(*self._tasks.values(), return_exceptions=True), timeout=grace_seconds)` 후 잔여 cancel
