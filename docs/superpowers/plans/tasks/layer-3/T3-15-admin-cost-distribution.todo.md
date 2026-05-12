---
name: T3-15-admin-cost-distribution
layer: 3
spec_refs: [spec-14 §5.2]
depends_on: [T3-13-admin-token-dep]
status: todo
---

# T3-15 — GET /api/v1/admin/cost-distribution (donut chart source)

**Goal:** Upstage 4 API 별 cost_usd SUM 집계 (document_parse / information_extraction / solar_pro_3 / document_classification). donut chart 의 source. 응답 shape 결정성 (모든 4 api key 항상 포함, 0 이라도).

## Files

- Modify: `backend/src/app/api/endpoints/admin.py` (cost-distribution 추가)
- Modify: `backend/src/app/observability/cost_repo.py` (distribution 함수)
- Create: `backend/tests/api/test_admin_cost_distribution.py`

## Acceptance test

```python
# tests/api/test_admin_cost_distribution.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_cost_distribution_unauthorized(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/cost-distribution")
    assert r.status_code == 401

@pytest.mark.asyncio
async def test_cost_distribution_all_4_apis_present(monkeypatch, seeded_cost_events_3_apis):
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/cost-distribution", headers={"x-admin-token": "s"})
    assert r.status_code == 200
    j = r.json()
    apis = {it["api"] for it in j["items"]}
    assert apis == {"document_parse", "information_extraction", "solar_pro_3", "document_classification"}

@pytest.mark.asyncio
async def test_cost_distribution_sum_matches(monkeypatch, seeded_cost_events_known):
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/cost-distribution", headers={"x-admin-token": "s"})
    total = sum(it["cost_usd"] for it in r.json()["items"])
    assert abs(total - seeded_cost_events_known["total_usd"]) < 1e-6
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: cost_events api 컬럼 enum 4종 ↔ 응답 항상 4 row
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-14 §5.2 응답 shape (`items: [{api, cost_usd}]`) + 4 api 강제 포함 정책

## Implementation pointer

- `cost_repo.distribution(session) -> list[dict]`:
  - `SELECT api, COALESCE(SUM(cost_usd), 0) FROM cost_events GROUP BY api`
  - 4 api 미존재 시 0 으로 채워 반환 (UX: donut 0% slice)
- 응답: `{ "items": [{"api": str, "cost_usd": float}] }` (4 항목, 정렬: cost_usd desc)
