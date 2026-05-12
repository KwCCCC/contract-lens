---
name: T3-19-openapi-dump
layer: 3
spec_refs: [spec-10 §10.4, spec-12 D-4]
depends_on: [T3-06-post-jobs, T3-07-sse-handler, T3-08-cancel, T3-09-opt-in, T3-10-get-result, T3-11-get-reports, T3-12-samples-list, T3-14-admin-stats, T3-15-admin-cost-distribution, T3-16-admin-per-api-stats, T3-17-admin-recent-errors]
status: todo
---

# T3-19 — `python -m app.prebake.openapi_dump` (git 커밋 대상)

**Goal:** FastAPI app 의 OpenAPI schema 를 `backend/openapi.json` 으로, SSE event Pydantic discriminated union schema 를 `backend/sse_schema.json` 으로 출력. 두 파일은 git 커밋 대상 + frontend gen 의 입력 + CI drift 검증의 source-of-truth.

## Files

- Create: `backend/src/app/prebake/__init__.py`, `backend/src/app/prebake/openapi_dump.py`
- Create: `backend/tests/prebake/__init__.py`, `backend/tests/prebake/test_openapi_dump.py`

## Acceptance test

```python
# tests/prebake/test_openapi_dump.py
import json, subprocess, sys, pathlib

def test_dump_runs_and_writes_two_files(tmp_path, monkeypatch):
    backend_dir = pathlib.Path("backend")
    monkeypatch.chdir(backend_dir)
    res = subprocess.run([sys.executable, "-m", "app.prebake.openapi_dump"], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    assert pathlib.Path("openapi.json").exists()
    assert pathlib.Path("sse_schema.json").exists()

def test_openapi_has_all_endpoints():
    spec = json.loads(pathlib.Path("backend/openapi.json").read_text())
    paths = set(spec["paths"].keys())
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

def test_operation_ids_snake_case():
    import re
    spec = json.loads(pathlib.Path("backend/openapi.json").read_text())
    for path, methods in spec["paths"].items():
        for verb, op in methods.items():
            if "operationId" in op:
                assert re.match(r"^[a-z][a-z0-9_]*$", op["operationId"]), (path, verb, op["operationId"])

def test_sse_schema_has_discriminator():
    s = json.loads(pathlib.Path("backend/sse_schema.json").read_text())
    # discriminated union by 'stage'
    assert "oneOf" in s or "anyOf" in s or "discriminator" in s
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: SSE event Pydantic union (T2-04/T2-05 의 StageEvent) → json schema dump 가능
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-10 §10.4 operationId 형식 + spec-12 D-4 openapi.json + sse_schema.json 의 git 커밋 대상 명세 1:1

## Implementation pointer

- `python -m app.prebake.openapi_dump`:
  1. `from app.main import create_app; app = create_app()`
  2. `spec = app.openapi()` → `openapi.json` write (indent=2, sort_keys=True for diff stability)
  3. `from app.sse.models import StageEvent; schema = StageEvent.model_json_schema()` → `sse_schema.json` write
- argv: 없음. 항상 cwd 기준 `openapi.json`, `sse_schema.json`
- exit 0 on success, 1 on import error
- decoding 안정성: `json.dump(..., indent=2, sort_keys=True, ensure_ascii=False)` (한글 STAGE_LABELS 가 깨지지 않게)
