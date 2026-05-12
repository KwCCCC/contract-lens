---
name: T3-08-cancel
layer: 3
spec_refs: [spec-10 §6.2, spec-8 §4.3]
depends_on: [T2-19-cancel-handler]
status: todo
---

# T3-08 — POST /api/v1/jobs/{id}/cancel

**Goal:** T2-19 의 `_mark_cancelled` 호출 + 상태 매트릭스 (404 unknown / 409 already terminal / 200 cancelled) 응답.

## Files

- Modify: `backend/src/app/api/endpoints/jobs.py` (cancel handler 추가)
- Create: `backend/tests/api/test_cancel.py`

## Acceptance test

```python
# tests/api/test_cancel.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_cancel_unknown_404():
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post("/api/v1/jobs/no-such/cancel", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 404
    assert r.json()["code"] == "job_not_found"

@pytest.mark.asyncio
async def test_cancel_running_200(seeded_running_job):
    job_id = seeded_running_job["job_id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post(f"/api/v1/jobs/{job_id}/cancel", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"

@pytest.mark.asyncio
async def test_cancel_done_409(seeded_done_job):
    job_id = seeded_done_job["job_id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post(f"/api/v1/jobs/{job_id}/cancel", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 409
    assert r.json()["code"] == "job_already_terminal"
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: T2-19 매트릭스 (3 case) ↔ endpoint 응답 1:1
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-10 §6.2 cancel 응답 shape (status: cancelled) + spec-8 §4.3 의 cooperative cancel 시그널 송신 확인

## Implementation pointer

- handler signature: `async def cancel(job_id: str, session: Session = Depends(get_session)) -> JSONResponse`
- T2-19 의 `mark_cancelled(job_id, session) -> Literal["cancelled","already_terminal","not_found"]` 분기:
  - "not_found" → HTTPException(404, code="job_not_found")
  - "already_terminal" → HTTPException(409, code="job_already_terminal")
  - "cancelled" → `{ "job_id": job_id, "status": "cancelled" }` + cancel 시그널 publish (T2-04 broker 가 SSE 측 종료 트리거)
- verify_origin dependency 부착
