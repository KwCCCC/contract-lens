---
name: T3-02-exception-handler
layer: 3
spec_refs: [spec-10 §9, spec-9 D-4]
depends_on: [T3-01-problem-details, T2-12-clause-extractor]
status: todo
---

# T3-02 — 전역 exception handler (RFC 7807)

**Goal:** FastAPI exception_handler 등록. 도메인 exception → status code + ErrorCode 매핑 표 적용 + Content-Type=`application/problem+json` 응답.

## Files

- Create: `backend/src/app/api/exceptions.py`
- Create: `backend/tests/api/test_exception_handler.py`

## Acceptance test

```python
# tests/api/test_exception_handler.py
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from app.api.exceptions import register_exception_handlers
from app.comparison.clause_extractor import NoClausesError
from app.upstage.errors import UpstageQuotaError, UpstageSchemaMismatch

def make_app():
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/raise/no-clauses")
    def _r1(): raise NoClausesError("no clauses")

    @app.get("/raise/quota")
    def _r2(): raise UpstageQuotaError("quota")

    @app.get("/raise/schema")
    def _r3(): raise UpstageSchemaMismatch("schema")
    return app

@pytest.mark.asyncio
async def test_no_clauses_422():
    async with AsyncClient(transport=ASGITransport(app=make_app()), base_url="http://t") as c:
        r = await c.get("/raise/no-clauses")
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    j = r.json()
    assert j["code"] == "analysis_no_clauses"

@pytest.mark.asyncio
async def test_upstage_quota_503():
    async with AsyncClient(transport=ASGITransport(app=make_app()), base_url="http://t") as c:
        r = await c.get("/raise/quota")
    assert r.status_code == 503
    assert r.json()["code"] == "upstage_quota"

@pytest.mark.asyncio
async def test_upstage_schema_502():
    async with AsyncClient(transport=ASGITransport(app=make_app()), base_url="http://t") as c:
        r = await c.get("/raise/schema")
    assert r.status_code == 502
    assert r.json()["code"] == "upstage_schema_mismatch"
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: 매핑 표 ↔ spec-10 §9.4 1:1 (table-driven test 자동 검증)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-10 §9 의 모든 도메인 exception 등록 확인 — `NoClausesError`, `UpstageQuotaError`, `UpstageSchemaMismatch`, `UpstageNetworkError`, `JobCancelledError`, `OptInExpiredError` 등

## Implementation pointer

- 매핑 표 (status, ErrorCode) dict:
  - NoClausesError → 422 / analysis_no_clauses
  - UpstageQuotaError → 503 / upstage_quota
  - UpstageSchemaMismatch → 502 / upstage_schema_mismatch
  - UpstageNetworkError → 502 / upstage_network
  - JobCancelledError → 410 / job_cancelled
  - OptInExpiredError → 410 / opt_in_expired
  - 기타 Exception → 500 / internal_error (raw msg 노출 금지, log.exception 만)
- `register_exception_handlers(app: FastAPI)` 형태로 main.py 가 호출
- response: `Response(content=ProblemDetails(...).model_dump_json(exclude_none=True), status_code=..., media_type="application/problem+json")`
