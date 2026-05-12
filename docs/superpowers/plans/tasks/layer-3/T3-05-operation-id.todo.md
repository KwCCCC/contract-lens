---
name: T3-05-operation-id
layer: 3
spec_refs: [spec-10 §10.4]
depends_on: [T0-09-app-factory]
status: todo
---

# T3-05 — operationId snake_case `<resource>_<action>`

**Goal:** FastAPI route 의 `operation_id` 자동 생성 함수 + app 부착. `pnpm gen` (T3-20) 이 TS 함수명으로 직접 사용.

## Files

- Create: `backend/src/app/api/operation_id.py`
- Create: `backend/tests/api/test_operation_id.py`

## Acceptance test

```python
# tests/api/test_operation_id.py
from fastapi import APIRouter, FastAPI
from app.api.operation_id import generate_operation_id, install_operation_id

def make_router():
    r = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])

    @r.post("/")
    def create(): ...

    @r.get("/{job_id}/events")
    def list_events(): ...

    @r.post("/{job_id}/cancel")
    def cancel(): ...

    return r

def test_generate_post_root():
    app = FastAPI()
    app.include_router(make_router())
    install_operation_id(app)
    op_ids = {r.operation_id for r in app.routes if hasattr(r, "operation_id")}
    assert "jobs_create" in op_ids
    assert "jobs_list_events" in op_ids
    assert "jobs_cancel" in op_ids

def test_snake_case_only():
    import re
    app = FastAPI()
    app.include_router(make_router())
    install_operation_id(app)
    for r in app.routes:
        if hasattr(r, "operation_id") and r.operation_id:
            assert re.match(r"^[a-z][a-z0-9_]*$", r.operation_id), r.operation_id
```

## DoD

- [ ] G-1: 2 test 통과
- [ ] G-2: N/A
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-10 §10.4 의 형식 `<resource>_<action>` snake_case 일치 — 모든 endpoint 검증 (T3-23 wire 후 통합 test)

## Implementation pointer

- `generate_operation_id(route: APIRoute) -> str`:
  - resource = route.tags[0] (or 첫 path segment), action = route.endpoint.__name__
  - return `f"{resource}_{action}"` (이미 snake_case 면 그대로)
- `install_operation_id(app: FastAPI)`:
  - `for route in app.routes: if isinstance(route, APIRoute): route.operation_id = generate_operation_id(route)`
- main.py 의 lifespan 또는 factory 마지막에 호출 (T3-23)
