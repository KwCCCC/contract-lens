---
name: T0-09-app-factory
layer: 0
spec_refs: [spec-1 §10, spec-10 §10, spec-10 §10.2]
depends_on: [T0-04-settings, T0-05-structlog, T0-07-alembic-init, T0-08-chroma-init]
status: todo
---

# T0-09 — FastAPI app factory + lifespan + GET /config + /healthz

**Goal:** `backend/src/app/main.py` FastAPI 앱 — lifespan 에서 DB engine + Chroma 검증 + logging 부착 + GET /api/v1/config (4 필드) + GET /healthz (minimal).

## Files

- Create: `backend/src/app/main.py`, `backend/src/app/api/router.py` (빈 APIRouter), `backend/src/app/api/endpoints/config.py`, `backend/src/app/api/endpoints/health.py`, `backend/tests/test_health.py`, `backend/tests/test_config.py`

## Acceptance test

```bash
cd backend
uv run uvicorn app.main:app --workers 1 --port 8001 &
sleep 2
curl -s http://localhost:8001/healthz | jq -e '.status == "ok"'
curl -s http://localhost:8001/api/v1/config | jq -e '.max_upload_mb == 30 and .max_pages == 100 and (.allowed_extensions | length) == 5 and .api_base_prefix == "/api/v1"'
pkill -f uvicorn
```

## DoD

- [ ] G-1: curl 두 응답 PASS
- [ ] G-2: `tests/test_config.py` + `tests/test_health.py` 단위 통과 (TestClient)
- [ ] G-3: ruff/mypy clean
- [ ] G-4: GET /api/v1/config 응답 = 4 필드 (`max_upload_mb`, `max_pages`, `allowed_extensions`, `api_base_prefix`). `/healthz` 응답 = `{"status": "ok"}` 200

## Implementation pointer

- spec-10 §10: `/api/v1/` prefix, `/healthz` 만 prefix 미적용 (minimal)
- spec-10 §10.2: GET /config 4 필드만 (CORS / Origin 등 운영 자체 노출 금지)
- lifespan asynccontextmanager: 시작 시 `configure_logging` + `verify_collections` + alembic check (옵션, dev only) + 종료 시 cleanup
- app = `FastAPI(title='계약돋보기 API', version='0.1.0', generate_unique_id_function=custom_operation_id)` — operationId 함수는 T3-05 에서 채움 (현재는 placeholder 함수)
- middleware/cors/exception handler 부착은 Layer 3 (T3-02, T3-03, T3-23) 에서
- 본 task 의 main.py 는 router include 3개 (config, health) 만. 후속 layer 가 import 해서 확장
