---
name: T3-09-opt-in
layer: 3
spec_refs: [spec-10 §6.2, spec-5 §10, spec-8 §7.3]
depends_on: [T2-16-opt-in-store]
status: todo
---

# T3-09 — POST /api/v1/jobs/{id}/opt-in

**Goal:** body `{ opt_in: bool, consent_acknowledged: bool }` 받아 OptInStore 에 first-write-wins 영속. consent_acknowledged=false 거부 (422). 사전 404 검증. audit trail 기록 (consent_acknowledged_at).

## Files

- Modify: `backend/src/app/api/endpoints/jobs.py` (opt-in handler 추가)
- Create: `backend/src/app/api/models/opt_in.py` (OptInRequest Pydantic)
- Create: `backend/tests/api/test_opt_in.py`

## Acceptance test

```python
# tests/api/test_opt_in.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_opt_in_unknown_404():
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post("/api/v1/jobs/no-such/opt-in", json={"opt_in": True, "consent_acknowledged": True}, headers={"origin": "http://localhost:3000"})
    assert r.status_code == 404

@pytest.mark.asyncio
async def test_opt_in_requires_consent_acknowledged(seeded_done_job_no_optin):
    job_id = seeded_done_job_no_optin["job_id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post(f"/api/v1/jobs/{job_id}/opt-in", json={"opt_in": True, "consent_acknowledged": False}, headers={"origin": "http://localhost:3000"})
    assert r.status_code == 422
    assert r.json()["code"] == "consent_required"

@pytest.mark.asyncio
async def test_opt_in_true_persists_report(seeded_done_job_no_optin):
    job_id = seeded_done_job_no_optin["job_id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.post(f"/api/v1/jobs/{job_id}/opt-in", json={"opt_in": True, "consent_acknowledged": True}, headers={"origin": "http://localhost:3000"})
    assert r.status_code == 200
    assert r.json()["opt_in"] is True
    assert "report_id" in r.json()

@pytest.mark.asyncio
async def test_opt_in_idempotent_first_write_wins(seeded_done_job_no_optin):
    job_id = seeded_done_job_no_optin["job_id"]
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r1 = await c.post(f"/api/v1/jobs/{job_id}/opt-in", json={"opt_in": True, "consent_acknowledged": True}, headers={"origin": "http://localhost:3000"})
        r2 = await c.post(f"/api/v1/jobs/{job_id}/opt-in", json={"opt_in": False, "consent_acknowledged": True}, headers={"origin": "http://localhost:3000"})
    assert r1.json()["report_id"] == r2.json().get("report_id")
    assert r2.json()["opt_in"] is True  # first wins
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: T2-16 OptInStore (TTL + first-write-wins) 통합 검증
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-5 §10 audit trail (consent_acknowledged_at, ip 익명 처리) + spec-8 §7.3 first-write-wins 1:1

## Implementation pointer

- `OptInRequest(BaseModel)`: `opt_in: bool`, `consent_acknowledged: bool`, `model_config = ConfigDict(extra="forbid")`
- handler:
  1. 사전 404: `jobs.get(job_id)` None → 404 / job_not_found
  2. consent_acknowledged=false → 422 / consent_required
  3. `opt_in_store.decide(job_id, opt_in, consent_acknowledged_at=now)` first-write-wins
  4. opt_in=True 면 OptInStore 의 cached report → reports table INSERT, report_id 반환
  5. opt_in=False 면 report_id=null + OptInStore TTL 만료 시 삭제 (sweeper 가 처리)
- verify_origin dependency 부착
