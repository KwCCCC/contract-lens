---
name: T3-18-cost-recorder
layer: 3
spec_refs: [spec-14 Q1]
depends_on: [T0-06-sqlmodel-tables]
status: todo
---

# T3-18 — `_record_job_error` helper (error_type only)

**Goal:** spec-9 의 모든 fatal catch site (`_analyze_with_stage_events`, `run_pipeline`) 가 호출하는 단일 helper. error_type (ErrorCode StrEnum value) 만 `jobs.last_error_type` 영속. raw exception 은 `log.exception()` 으로 stdout 만 — DB 절대 비저장 (PII 보호).

## Files

- Create: `backend/src/app/observability/error_recorder.py`
- Create: `backend/tests/observability/__init__.py`, `backend/tests/observability/test_error_recorder.py`

## Acceptance test

```python
# tests/observability/test_error_recorder.py
import pytest
from app.observability.error_recorder import record_job_error
from app.upstage.errors import UpstageQuotaError, UpstageSchemaMismatch, ErrorCode

def test_quota_persists_strenum(session, seeded_running_job):
    job_id = seeded_running_job["job_id"]
    record_job_error(session, job_id, UpstageQuotaError("rate limit"))
    job = session.get_job(job_id)
    assert job.last_error_type == ErrorCode.UPSTAGE_QUOTA.value
    assert job.status == "failed"
    assert "rate limit" not in (job.last_error_type or "")  # raw msg blocked

def test_schema_mismatch(session, seeded_running_job):
    job_id = seeded_running_job["job_id"]
    record_job_error(session, job_id, UpstageSchemaMismatch("missing field"))
    job = session.get_job(job_id)
    assert job.last_error_type == ErrorCode.UPSTAGE_SCHEMA_MISMATCH.value

def test_unknown_exception_maps_internal(session, seeded_running_job):
    job_id = seeded_running_job["job_id"]
    record_job_error(session, job_id, RuntimeError("internal pii: /Users/foo/secret.pdf"))
    job = session.get_job(job_id)
    assert job.last_error_type == ErrorCode.INTERNAL_ERROR.value
    assert "/Users/foo" not in (job.last_error_type or "")

def test_log_exception_invoked(caplog, session, seeded_running_job):
    job_id = seeded_running_job["job_id"]
    with caplog.at_level("ERROR"):
        record_job_error(session, job_id, RuntimeError("boom"))
    # stack trace logged to stdout (caplog), not to DB
    assert any("boom" in rec.message or "RuntimeError" in rec.message for rec in caplog.records)
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: spec-9 의 catch site (Layer 2) 가 본 helper 호출하도록 wire (T3-23 마지막에 검증)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-14 Q1 정책: DB 에는 ErrorCode StrEnum value 만, 원본 exception 은 stdout 로그만

## Implementation pointer

- `record_job_error(session, job_id, exc) -> None`:
  1. `code = exception_to_error_code(exc)` (T3-02 매핑 표 재사용 — 공통 dict)
  2. `update jobs set status='failed', last_error_type=code.value, completed_at=now() where id=:job_id`
  3. `log.exception("job %s failed: %s", job_id, type(exc).__name__)` — stdout only
- 매핑 dict 는 T3-02 와 공유 (single source: `app/api/exception_map.py` 신설 or T3-02 export)
- exception_to_error_code(exc) 의 default = `ErrorCode.INTERNAL_ERROR`
