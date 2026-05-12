---
name: T3-11-get-reports
layer: 3
spec_refs: [spec-10 §6.4]
depends_on: [T2-01-report-response-models]
status: todo
---

# T3-11 — GET /api/v1/reports/{id}

**Goal:** reports table 단순 조회. Mode A (Tier 1 prebaked report) / Mode B (opt-in 영속) 공유 자원. 404/200.

## Files

- Create: `backend/src/app/api/endpoints/reports.py`
- Create: `backend/tests/api/test_reports_endpoint.py`

## Acceptance test

```python
# tests/api/test_reports_endpoint.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_get_report_404():
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/reports/no-such", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 404
    assert r.json()["code"] == "report_not_found"

@pytest.mark.asyncio
async def test_get_report_200_mode_a(prebaked_report_id):
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(f"/api/v1/reports/{prebaked_report_id}", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 200
    j = r.json()
    assert "cards" in j and "risk_summary" in j

@pytest.mark.asyncio
async def test_get_report_200_mode_b(persisted_optin_report_id):
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(f"/api/v1/reports/{persisted_optin_report_id}", headers={"origin": "http://localhost:3000"})
    assert r.status_code == 200
    assert "cards" in r.json()
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: N/A (단순 조회)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-10 §6.4 응답 shape = ReportResponse (T2-01) 그대로 반환

## Implementation pointer

- handler: `async def get_report(report_id: str, session: Session = Depends(get_session)) -> ReportResponse`
- `reports.get(report_id)` None → 404 / report_not_found
- 존재 → DB row 의 JSON column → ReportResponse.model_validate → 반환
- response_model=ReportResponse 로 OpenAPI 스키마 자동 생성
- verify_origin dependency 부착
