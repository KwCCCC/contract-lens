---
name: T3-10-get-result
layer: 3
spec_refs: [spec-10 §6.1, spec-8 §7.5]
depends_on: [T2-17-result-resolver]
status: todo
---

# T3-10 — GET /api/v1/jobs/{id}/result

**Goal:** jobs.status + OptInStore + reports 결합 매트릭스 (5종 응답: 200 from cache / 200 from reports / 200 from optin store / 410 failed-or-cancelled-통일 / 425 too early / 404).

## Files

- Modify: `backend/src/app/api/endpoints/jobs.py` (get_result 추가)
- Create: `backend/tests/api/test_get_result.py`

## Acceptance test

```python
# tests/api/test_get_result.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_result_unknown_404():
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/jobs/no-such/result", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 404

@pytest.mark.asyncio
async def test_result_running_425(seeded_running_job):
    job_id = seeded_running_job["job_id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(f"/api/v1/jobs/{job_id}/result", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 425

@pytest.mark.asyncio
async def test_result_done_no_optin_returns_from_optin_store(seeded_done_job_no_optin):
    job_id = seeded_done_job_no_optin["job_id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(f"/api/v1/jobs/{job_id}/result", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 200
    assert "report" in r.json()

@pytest.mark.asyncio
async def test_result_done_optin_true_returns_from_reports(seeded_done_job_optin_true):
    job_id = seeded_done_job_optin_true["job_id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(f"/api/v1/jobs/{job_id}/result", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 200
    assert "report" in r.json() and "report_id" in r.json()

@pytest.mark.asyncio
async def test_result_failed_or_cancelled_410(seeded_failed_job):
    job_id = seeded_failed_job["job_id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(f"/api/v1/jobs/{job_id}/result", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 410
    j = r.json()
    assert j["code"] in ("job_failed", "job_cancelled")
    assert "detail" in j  # contains jobs.status or completed_at hint
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: T2-17 result_resolver 의 5 매트릭스 ↔ HTTP code 1:1
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-10 §6.1 매트릭스 + spec-8 §7.5 410 통일 정책 적용

## Implementation pointer

- T2-17 `resolve_result(job_id, session, opt_in_store) -> ResolvedResult`:
  - `("not_found", None)` → 404
  - `("running", None)` → 425 / job_running
  - `("done_optin_pending", report_dict)` → 200 from OptInStore
  - `("done_optin_true", report_id, report)` → 200 from reports
  - `("done_optin_false", None)` → 410 / opt_in_declined (또는 cleanup 후 404 — spec-8 §7.5 결정 통일)
  - `("failed", error_type)` / `("cancelled", None)` → 410 with detail (jobs.status, completed_at)
- 응답 shape: `{ status, report_id?, report?, detail? }`
- verify_origin dependency 부착
