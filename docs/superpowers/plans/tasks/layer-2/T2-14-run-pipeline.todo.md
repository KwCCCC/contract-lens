---
name: T2-14-run-pipeline
layer: 2
spec_refs: [spec-8 §2.1]
depends_on: [T2-08-analyze-core, T2-13-stage-events-wrapper, T1-15-cache-repo, T2-07-cleanup-4-stage]
status: todo
---

# T2-14 — run_pipeline 메인 코루틴

**Goal:** `pipeline/runner.py` 의 `async def run_pipeline(job_id: str) -> None` — `_stream_and_hash` 후 cache lookup (hit → 즉시 finalizing/done) → contract type classify → `_analyze_with_stage_events` → NoClausesError catch (failed + RFC 7807 ProblemDetails 영속) → finalizing → done. cancel/SIGTERM 시 `_mark_cancelled` + cleanup.

## Files

- Modify: `backend/src/app/pipeline/runner.py` (T2-05 의 헬퍼 + `run_pipeline` 본문)
- Create: `backend/tests/pipeline/test_run_pipeline.py`

## Acceptance test

```python
# tests/pipeline/test_run_pipeline.py
import pytest
import asyncio
from app.pipeline.runner import run_pipeline

@pytest.mark.asyncio
async def test_happy_path_done(monkeypatch, session, broker, queued_job):
    _patch_upstage_pipeline_ok(monkeypatch)
    await run_pipeline(queued_job.id)
    j = _get_job(session, queued_job.id)
    assert j.status == "done"
    assert j.current_stage == "done"

@pytest.mark.asyncio
async def test_cache_hit_short_circuits(monkeypatch, session, broker, queued_job):
    # 동일 sha 의 cache_entries 시드
    _seed_cache(session, queued_job.sha256, report_blob='{"contract_type":"x"}')
    _patch_stream_and_hash(monkeypatch, sha256=queued_job.sha256)
    await run_pipeline(queued_job.id)
    j = _get_job(session, queued_job.id)
    assert j.status == "done"
    # analyze_to_clean_report 미호출 검증
    assert _analyze_call_count() == 0

@pytest.mark.asyncio
async def test_no_clauses_error_to_failed_with_problem_details(monkeypatch, session, broker, queued_job):
    _patch_upstage_pipeline_empty(monkeypatch)  # extract → 0 clauses
    await run_pipeline(queued_job.id)
    j = _get_job(session, queued_job.id)
    assert j.status == "failed"
    assert j.problem_details["title"] == "no_carded_clauses"
    assert j.problem_details["status"] == 410

@pytest.mark.asyncio
async def test_cancel_during_running(monkeypatch, session, broker, queued_job, task_manager):
    _patch_upstage_pipeline_slow(monkeypatch)  # 분석 단계가 sleep
    task = asyncio.create_task(run_pipeline(queued_job.id))
    task_manager.register(queued_job.id, task)
    await asyncio.sleep(0.1)
    task_manager.cancel(queued_job.id)
    with pytest.raises(asyncio.CancelledError):
        await task
    j = _get_job(session, queued_job.id)
    assert j.status == "cancelled"

@pytest.mark.asyncio
async def test_unexpected_exception_to_failed(monkeypatch, session, broker, queued_job):
    def _boom(*a, **kw):
        raise RuntimeError("oops")
    monkeypatch.setattr("app.analysis.stage_events._analyze_with_stage_events", _boom)
    await run_pipeline(queued_job.id)
    j = _get_job(session, queued_job.id)
    assert j.status == "failed"
    assert j.problem_details["status"] == 500
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: cache_entries lookup 정합 (T1-15 repo)
- [ ] G-3: mypy strict + ruff clean. `run_pipeline(job_id: str) -> None` 시그니처 고정
- [ ] G-4: spec-8 §2.1 9 stage 순서 = runner.py 의 호출 순서 1:1 (자동 검증 `grep -E "_enter_stage.*'(parsing|classifying|extracting|retrieving|comparing|finalizing)'"`)

## Implementation pointer

- spec-8 §2.1: run_pipeline 의 메인 흐름
- main except 3종: `asyncio.CancelledError` → `_mark_cancelled` + re-raise, `NoClausesError` → `_mark_failed(410)`, 그 외 `Exception` → `_mark_failed(500)`
- ProblemDetails (RFC 7807): `{ "type": "about:blank", "title": "no_carded_clauses", "status": 410, "detail": "..." }`
- 호출 의존성: `_stream_and_hash` (T2-06) → cache lookup (T1-15) → contract type classify (T1-08) → `_analyze_with_stage_events` (T2-13) → `_complete_pipeline_pending_optin` (T2-18) → `_mark_done`
- cleanup = finally 블록에서 `cleanup_after_pipeline(job_id, outcome, tmp_path)` 호출
