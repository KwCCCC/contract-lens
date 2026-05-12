---
name: T3-23-app-factory-wire
layer: 3
spec_refs: [spec-1 §10]
depends_on: [T3-02-exception-handler, T3-03-cors-verify-origin, T3-05-operation-id, T3-06-post-jobs, T3-07-sse-handler, T3-08-cancel, T3-09-opt-in, T3-10-get-result, T3-11-get-reports, T3-12-samples-list, T3-14-admin-stats, T3-15-admin-cost-distribution, T3-16-admin-per-api-stats, T3-17-admin-recent-errors, T3-18-cost-recorder, T2-15-task-manager-singleton, T2-16-opt-in-store]
status: todo
---

# T3-23 — app factory wire (lifespan 통합)

**Goal:** `app/main.py` 의 `create_app()` 가 lifespan 에서 (1) 모든 router include, (2) install_middleware (CORS + request_id), (3) register_exception_handlers, (4) install_operation_id, (5) STAGE_LABELS import (init 검증), (6) TaskManager singleton 부착, (7) OptInStore + 60s sweeper 부착 — 단일 progression 으로 빈틈 없는 wire 완성.

## Files

- Modify: `backend/src/app/main.py`
- Create: `backend/tests/test_app_factory_wire.py`
- Create: `backend/tests/integration/test_full_pipeline.py`

## Acceptance test

```python
# tests/test_app_factory_wire.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import create_app

def test_all_routers_included():
    app = create_app()
    paths = {r.path for r in app.routes if hasattr(r, "path")}
    expected = {
        "/api/v1/jobs", "/api/v1/jobs/{job_id}/events", "/api/v1/jobs/{job_id}/cancel",
        "/api/v1/jobs/{job_id}/opt-in", "/api/v1/jobs/{job_id}/result",
        "/api/v1/reports/{report_id}",
        "/api/v1/samples", "/api/v1/samples/{sample_id}",
        "/api/v1/admin/stats", "/api/v1/admin/cost-distribution",
        "/api/v1/admin/per-api-stats", "/api/v1/admin/recent-errors",
        "/api/v1/config", "/api/v1/health",
    }
    assert expected <= paths

def test_stage_labels_import_validated():
    # STAGE_LABELS 의 invariant (모든 Stage enum 이 dict key) 가 import 시점에 검증되어야 함
    from app.api.schemas.stage_labels import STAGE_LABELS, Stage
    assert all(s.value in STAGE_LABELS for s in Stage)

@pytest.mark.asyncio
async def test_task_manager_singleton_in_app_state():
    app = create_app()
    assert hasattr(app.state, "task_manager")
    assert hasattr(app.state, "opt_in_store")

@pytest.mark.asyncio
async def test_opt_in_sweeper_runs(monkeypatch):
    # 60s sweeper 가 lifespan 에서 spawn 되어야 함
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        await c.get("/api/v1/health")
    assert app.state.opt_in_store._sweeper_task is not None

@pytest.mark.asyncio
async def test_exception_handler_wraps_no_clauses():
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        # 의도적으로 빈 PDF → NoClausesError → 422 problem+json
        r = await c.post("/api/v1/jobs",
                         files={"file": ("empty.pdf", b"%PDF-1.4 empty", "application/pdf")},
                         headers={"origin": "http://localhost:3000"})
    # 빈 PDF 가 즉시 422 또는 비동기 fail 후 GET /result 가 410 — 본 test 는 422 또는 202 만 허용
    assert r.status_code in (422, 202)
```

```python
# tests/integration/test_full_pipeline.py — Mode B Tier 2 단일 시나리오
import pytest, asyncio, json
from httpx import AsyncClient, ASGITransport
from app.main import create_app

@pytest.mark.asyncio
async def test_full_pipeline_9_stages(monkeypatch, unique_pdf_bytes, stub_upstage):
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t", timeout=30) as c:
        r = await c.post("/api/v1/jobs",
                         files={"file": ("u.pdf", unique_pdf_bytes, "application/pdf")},
                         headers={"origin": "http://localhost:3000"})
        assert r.status_code == 202
        job_id = r.json()["job_id"]

        stages: list[str] = []
        async with c.stream("GET", f"/api/v1/jobs/{job_id}/events",
                            headers={"origin": "http://localhost:3000"}) as s:
            async for line in s.aiter_lines():
                if line.startswith("data:"):
                    payload = json.loads(line[5:].strip())
                    if "stage" in payload:
                        stages.append(payload["stage"])
                if "event: done" in line or any(p == "done" for p in stages):
                    break

        assert stages[0] == "queued"
        assert stages[-1] == "done"
        assert {"parsing","classifying","extracting","comparing_standard",
                "comparing_precedent","comparing_stat","rendering"} <= set(stages)

        r2 = await c.get(f"/api/v1/jobs/{job_id}/result",
                         headers={"origin": "http://localhost:3000"})
        assert r2.status_code == 200
        assert "report" in r2.json()
```

## DoD

- [ ] G-1: 5 unit test + 1 통합 test (Mode B 9 stage) 통과
- [ ] G-2: 모든 router + middleware + exception handler + operation_id 부착. STAGE_LABELS init 검증
- [ ] G-3: mypy strict + ruff clean — 전체 src/
- [ ] G-4: spec-1 §10 의 lifespan 항목 7종 1:1. spec-9 fatal catch site 가 T3-18 호출하는지 검증 (grep)

## Implementation pointer

- `create_app() -> FastAPI`:
  ```python
  app = FastAPI(lifespan=lifespan)
  install_middleware(app, allowed_origins=settings.CORS_ALLOWED_ORIGINS)
  register_exception_handlers(app)
  app.include_router(jobs.router, prefix="/api/v1")
  app.include_router(reports.router, prefix="/api/v1")
  app.include_router(samples.router, prefix="/api/v1")
  app.include_router(admin.router, prefix="/api/v1")
  app.include_router(config.router, prefix="/api/v1")
  app.include_router(health.router, prefix="/api/v1")
  install_operation_id(app)
  return app
  ```
- `@asynccontextmanager async def lifespan(app)`:
  - `from app.api.schemas.stage_labels import STAGE_LABELS  # noqa — init 검증 발동`
  - `app.state.task_manager = TaskManager()`
  - `app.state.opt_in_store = OptInStore(ttl_seconds=...)`
  - `sweeper_task = asyncio.create_task(opt_in_store.sweep_loop(60))`
  - `app.state.opt_in_store._sweeper_task = sweeper_task`
  - yield
  - cleanup: `sweeper_task.cancel()` + `await task_manager.shutdown(grace=...)`
- spec-9 fatal catch site grep 검증: `grep -rn "record_job_error" backend/src/app/comparison/ backend/src/app/pipeline/` 가 ≥ 2 hits (analyze_with_stage_events + run_pipeline 모두 호출)
