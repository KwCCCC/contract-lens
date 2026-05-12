---
name: T3-17-admin-recent-errors
layer: 3
spec_refs: [spec-14 §5.4]
depends_on: [T3-13-admin-token-dep]
status: todo
---

# T3-17 — GET /api/v1/admin/recent-errors

**Goal:** 최근 5분 (since_5min) 의 jobs.last_error_type 만 노출. raw exception / stack trace 절대 비포함 (PII 차단). count + 분포.

## Files

- Modify: `backend/src/app/api/endpoints/admin.py` (recent-errors 추가)
- Modify: `backend/src/app/observability/cost_repo.py` (recent_errors 함수)
- Create: `backend/tests/api/test_admin_recent_errors.py`

## Acceptance test

```python
# tests/api/test_admin_recent_errors.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_recent_errors_unauthorized(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/recent-errors")
    assert r.status_code == 401

@pytest.mark.asyncio
async def test_recent_errors_no_raw_exception(monkeypatch, seeded_jobs_with_errors):
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/recent-errors", headers={"x-admin-token": "s"})
    assert r.status_code == 200
    body_text = r.text
    # raw PII or stacktrace tokens must not leak
    assert "Traceback" not in body_text
    assert "PermissionError" not in body_text  # raw class name
    assert "/Users/" not in body_text  # filesystem path
    for it in r.json()["items"]:
        assert set(it.keys()) <= {"error_type", "count", "last_at"}

@pytest.mark.asyncio
async def test_recent_errors_5min_window(monkeypatch, seeded_jobs_old_and_new_errors):
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/recent-errors", headers={"x-admin-token": "s"})
    types = {it["error_type"] for it in r.json()["items"]}
    assert "upstage_quota" in types  # within 5min
    assert "stale_old" not in types  # > 5min ago excluded
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: 5분 윈도우 boundary 검증 (4:59 포함 / 5:01 제외)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-14 §5.4 의 응답 shape (`items: [{error_type, count, last_at}]`) + raw exception 비노출 정책 1:1

## Implementation pointer

- `cost_repo.recent_errors(session, window_seconds=300) -> list[dict]`:
  - `SELECT last_error_type AS error_type, COUNT(*) AS count, MAX(completed_at) AS last_at FROM jobs WHERE status IN ('failed','cancelled') AND completed_at >= now()-300s AND last_error_type IS NOT NULL GROUP BY last_error_type`
  - 정렬: count desc, last_at desc
- last_error_type 은 T3-18 `_record_job_error` 가 ErrorCode StrEnum value 만 저장 (raw exception type/message 차단)
