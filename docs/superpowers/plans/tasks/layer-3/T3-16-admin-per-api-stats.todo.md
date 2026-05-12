---
name: T3-16-admin-per-api-stats
layer: 3
spec_refs: [spec-14 §5.3]
depends_on: [T3-13-admin-token-dep]
status: todo
---

# T3-16 — GET /api/v1/admin/per-api-stats

**Goal:** api 별 count + avg_latency_ms + sum_cost_usd 통계. 테이블/막대그래프 source. 4 api 모두 포함 (0/None 보정).

## Files

- Modify: `backend/src/app/api/endpoints/admin.py` (per-api-stats 추가)
- Modify: `backend/src/app/observability/cost_repo.py` (per_api_stats 함수)
- Create: `backend/tests/api/test_admin_per_api_stats.py`

## Acceptance test

```python
# tests/api/test_admin_per_api_stats.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_per_api_unauthorized(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/per-api-stats")
    assert r.status_code == 401

@pytest.mark.asyncio
async def test_per_api_shape(monkeypatch, seeded_cost_events_known):
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/per-api-stats", headers={"x-admin-token": "s"})
    assert r.status_code == 200
    j = r.json()["items"]
    for it in j:
        assert set(it.keys()) == {"api", "count", "avg_latency_ms", "sum_cost_usd"}
    apis = {it["api"] for it in j}
    assert {"document_parse", "information_extraction", "solar_pro_3", "document_classification"} <= apis

@pytest.mark.asyncio
async def test_per_api_avg_latency_matches(monkeypatch, seeded_cost_events_known):
    monkeypatch.setenv("ADMIN_TOKEN", "s")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/per-api-stats", headers={"x-admin-token": "s"})
    dp = next(it for it in r.json()["items"] if it["api"] == "document_parse")
    assert abs(dp["avg_latency_ms"] - seeded_cost_events_known["document_parse_avg_ms"]) < 1.0
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: cost_events 의 latency_ms / cost_usd 통계 정확도 (avg, sum, count)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-14 §5.3 의 응답 shape (`items: [{api, count, avg_latency_ms, sum_cost_usd}]`) 1:1

## Implementation pointer

- `cost_repo.per_api_stats(session) -> list[dict]`:
  - `SELECT api, COUNT(*), AVG(latency_ms), SUM(cost_usd) FROM cost_events GROUP BY api`
  - 4 api 모두 보장 (LEFT JOIN against enum or post-merge default)
  - count=0 인 api 의 avg_latency_ms=0.0
- 정렬: count desc → api asc
