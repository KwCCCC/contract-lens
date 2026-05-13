---
name: T3-03-cors-verify-origin
layer: 3
spec_refs: [spec-10 §10]
depends_on: [T0-04-settings]
status: todo
---

# T3-03 — CORS strict + verify_origin dependency

**Goal:** `api/middleware.py` 에 (1) FastAPI CORSMiddleware 부착 (allow_credentials=False, methods 3종, headers 3종), (2) `verify_origin` dependency (Origin/Referer prefix 매칭) 정의, (3) `request_id` 미들웨어 (X-Request-ID echo or generate).

## Files

- Create: `backend/src/app/api/middleware.py`
- Create: `backend/src/app/api/deps.py` (verify_origin export 시작점)
- Create: `backend/tests/api/test_middleware.py`

## Acceptance test

```python
# tests/api/test_middleware.py
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI, Depends
from app.api.middleware import install_middleware
from app.api.deps import verify_origin

def make_app(origins: list[str]):
    app = FastAPI()
    install_middleware(app, allowed_origins=origins)

    @app.get("/ping", dependencies=[Depends(verify_origin)])
    def _p(): return {"ok": True}

    return app

@pytest.mark.asyncio
async def test_cors_preflight_allowed():
    app = make_app(["http://localhost:3000"])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.options("/ping", headers={"origin": "http://localhost:3000", "access-control-request-method": "GET"})
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "POST" in r.headers["access-control-allow-methods"]
    assert "x-admin-token" in r.headers["access-control-allow-headers"].lower()

@pytest.mark.asyncio
async def test_cors_disallowed_origin():
    app = make_app(["http://localhost:3000"])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.options("/ping", headers={"origin": "http://evil.com", "access-control-request-method": "GET"})
    assert "access-control-allow-origin" not in {k.lower(): v for k, v in r.headers.items()}

@pytest.mark.asyncio
async def test_verify_origin_blocks_missing_header():
    app = make_app(["http://localhost:3000"])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/ping")  # no Origin/Referer
    assert r.status_code == 403

@pytest.mark.asyncio
async def test_request_id_echo():
    app = make_app(["http://localhost:3000"])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/ping", headers={"origin": "http://localhost:3000", "x-request-id": "rid-123"})
    assert r.headers.get("x-request-id") == "rid-123"
```

## DoD

- [x] G-1: 4 test 통과
- [x] G-2: N/A
- [x] G-3: mypy strict + ruff clean
- [x] G-4: spec-10 §10 의 (allow_credentials=False / methods=['GET','POST','OPTIONS'] / headers=['content-type','x-admin-token','x-request-id']) 1:1 일치 (D-10: spec-10 §10.1 본문 outdated, task body = SSOT)

## Implementation pointer

- `install_middleware(app, allowed_origins)`:
  - `app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_credentials=False, allow_methods=["GET","POST","OPTIONS"], allow_headers=["content-type","x-admin-token","x-request-id"], expose_headers=["x-request-id"])`
  - request_id 미들웨어: `request.state.request_id = request.headers.get("x-request-id") or uuid.uuid4().hex` + response header echo
- `verify_origin(request)`:
  - Settings.CORS_ALLOWED_ORIGINS 와 Origin / Referer (둘 중 하나 충분) prefix 매칭
  - 미일치 → `HTTPException(403)` (RFC 7807 wrapping 은 T3-02 가 처리)
  - 425 misuse 는 spec-10 미주: 405 fallback (별도 처리 없음)
