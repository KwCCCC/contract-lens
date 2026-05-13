---
name: T2-05-stage-machine
layer: 2
spec_refs: [spec-8 §3.3, spec-8 §4.3]
depends_on: [T2-03-task-manager]
status: todo
---

# T2-05 — Stage state machine (_enter_stage / _mark_failed / _mark_cancelled)

**Goal:** `pipeline/runner.py` 일부 — `_enter_stage(job_id, stage)` (UPDATE jobs SET current_stage=? , current_stage_started_at=CURRENT_TIMESTAMP WHERE id=? AND status='running' RETURNING ...) + rowcount=0 → RuntimeError + `_transition_running` (status='queued' → 'running') + `_mark_failed(job_id, problem)` + `_mark_cancelled(job_id)` (WHERE status IN ('queued','running')).

## Files

- Create: `backend/src/app/pipeline/runner.py` (state machine 헬퍼만 — `run_pipeline` 본문은 T2-14)
- Create: `backend/tests/pipeline/test_stage_machine.py`

## Acceptance test

```python
# tests/pipeline/test_stage_machine.py
import pytest
from sqlmodel import Session
from app.pipeline.runner import (
    _enter_stage, _transition_running, _mark_failed, _mark_cancelled,
)
from app.db.repos.jobs import insert_job, get_job
from tests.fixtures.db import session  # T0-10 conftest

def test_transition_queued_to_running(session: Session):
    job_id = insert_job(session, sha256="a"*64, contract_type=None)
    _transition_running(session, job_id)
    assert get_job(session, job_id).status == "running"

def test_enter_stage_updates_timestamp(session: Session):
    job_id = insert_job(session, sha256="b"*64, contract_type=None)
    _transition_running(session, job_id)
    _enter_stage(session, job_id, "parsing")
    j = get_job(session, job_id)
    assert j.current_stage == "parsing"
    assert j.current_stage_started_at is not None

def test_enter_stage_rejects_non_running(session: Session):
    job_id = insert_job(session, sha256="c"*64, contract_type=None)
    # status='queued' 상태에서 _enter_stage 호출 → RuntimeError
    with pytest.raises(RuntimeError):
        _enter_stage(session, job_id, "parsing")

def test_mark_failed_sets_problem_details(session: Session):
    job_id = insert_job(session, sha256="d"*64, contract_type=None)
    _transition_running(session, job_id)
    _mark_failed(session, job_id, {"type": "about:blank", "title": "x", "status": 500})
    j = get_job(session, job_id)
    assert j.status == "failed"
    assert j.problem_details["status"] == 500

def test_mark_cancelled_only_from_queued_or_running(session: Session):
    job_id = insert_job(session, sha256="e"*64, contract_type=None)
    _transition_running(session, job_id)
    rc = _mark_cancelled(session, job_id)
    assert rc == 1
    j = get_job(session, job_id)
    assert j.status == "cancelled"

def test_mark_cancelled_after_done_rejects(session: Session):
    job_id = insert_job(session, sha256="f"*64, contract_type=None)
    _transition_running(session, job_id)
    # 직접 status='done' 으로 강제 변경 후 cancel 시도
    session.exec("UPDATE jobs SET status='done' WHERE id=?", (job_id,))
    session.commit()
    rc = _mark_cancelled(session, job_id)
    assert rc == 0
```

## DoD

- [ ] G-1: 6 test 통과
- [ ] G-2: SQLite UPDATE WHERE 의 rowcount 정합
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-8 §3.3 의 9 stage 정확히 (queued / parsing / classifying / extracting / retrieving / comparing / finalizing / done / failed / cancelled) + Literal 정의 1군데 (`pipeline/runner.py` 상단)

## Implementation pointer

- spec-8 §3.3: stage 전이 표
- spec-8 §4.3: cancel 조건 = `status IN ('queued', 'running')`
- `_enter_stage` rowcount=0 = race (다른 워커가 이미 cancel/fail). RuntimeError → run_pipeline 의 main except 가 잡아서 cleanup
- `_mark_cancelled` 반환 = `cursor.rowcount` — Layer 3 cancel endpoint 가 200/409 분기에 사용
- `problem_details` 는 JSON column (T0-08 schema)
