---
name: T3-14-admin-stats
layer: 3
spec_refs: [spec-14 §5, spec-14 §6]
depends_on: [T3-13-admin-token-dep, T2-03-task-manager]
status: todo
---

# T3-14 — GET /api/v1/admin/stats (KPI 3 카드)

**Goal:** running_jobs (TaskManager.size) + total_cost_usd (since_start SUM) + cost_per_analysis_usd (SUM/COUNT) 3 KPI 카드 source. 응답 shape spec-14 §6 의 admin SPA 카드 JSON 과 1:1.

## Files

- Create: `backend/src/app/api/endpoints/admin.py`
- Create: `backend/src/app/observability/__init__.py`, `backend/src/app/observability/cost_repo.py`
- Create: `backend/tests/api/test_admin_stats.py`

## Acceptance test

```python
# tests/api/test_admin_stats.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_admin_stats_unauthorized(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "secret")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/stats")
    assert r.status_code == 401

@pytest.mark.asyncio
async def test_admin_stats_shape(monkeypatch, seeded_cost_events):
    monkeypatch.setenv("ADMIN_TOKEN", "secret")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/stats", headers={"x-admin-token": "secret"})
    assert r.status_code == 200
    j = r.json()
    assert set(j.keys()) == {"running_jobs", "total_cost_usd", "cost_per_analysis_usd"}
    assert isinstance(j["running_jobs"], int)
    assert isinstance(j["total_cost_usd"], (int, float))
    assert isinstance(j["cost_per_analysis_usd"], (int, float))

@pytest.mark.asyncio
async def test_admin_stats_cost_per_analysis_correct(monkeypatch, seeded_cost_events_known):
    monkeypatch.setenv("ADMIN_TOKEN", "secret")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/v1/admin/stats", headers={"x-admin-token": "secret"})
    expected = seeded_cost_events_known["total_usd"] / seeded_cost_events_known["analysis_count"]
    assert abs(r.json()["cost_per_analysis_usd"] - expected) < 1e-6
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: cost_events INSERT (Layer 2 hook) → 응답 누적 1:1
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-14 §5 KPI 3 정의 + spec-14 §6 응답 JSON shape (`running_jobs`, `total_cost_usd`, `cost_per_analysis_usd`) 1:1. analysis 카운트는 jobs.status=done 만 (failed/cancelled 제외)

## Implementation pointer

- `cost_repo.kpi(session) -> dict`:
  - `running_jobs` = TaskManager.size (process 내 live tasks)
  - `total_cost_usd` = SELECT SUM(cost_usd) FROM cost_events (since process start filter는 spec-14 결정: process_start_ts 변수 또는 전체합 — 본 task 는 전체합으로)
  - `analyses` = SELECT COUNT(*) FROM jobs WHERE status='done'
  - `cost_per_analysis_usd` = total_cost_usd / analyses (analyses=0 시 0.0)
- handler: `Depends(verify_admin_token)` + `Depends(get_session)` + TaskManager singleton 주입
