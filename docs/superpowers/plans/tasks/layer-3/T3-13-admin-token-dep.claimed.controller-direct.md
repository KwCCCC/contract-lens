---
name: T3-13-admin-token-dep
layer: 3
spec_refs: [spec-14 D-3]
depends_on: [T0-04-settings]
status: todo
---

# T3-13 — verify_admin_token dependency

**Goal:** header `X-Admin-Token` 이 `Settings.ADMIN_TOKEN` (env) 과 일치 시 통과. 미일치 또는 미부여 → 401. ADMIN_TOKEN env 미설정 (None/빈문자) 시 모든 admin endpoint 비활성 = 401 fail-closed.

## Files

- Modify: `backend/src/app/api/deps.py` (verify_admin_token 추가)
- Create: `backend/tests/api/test_verify_admin_token.py`

## Acceptance test

```python
# tests/api/test_verify_admin_token.py
import pytest
from fastapi import Depends, FastAPI
from httpx import AsyncClient, ASGITransport
from app.api.deps import verify_admin_token

def make_app():
    app = FastAPI()
    @app.get("/admin/ping", dependencies=[Depends(verify_admin_token)])
    def _p(): return {"ok": True}
    return app

@pytest.mark.asyncio
async def test_missing_header_401(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "secret-xyz")
    async with AsyncClient(transport=ASGITransport(app=make_app()), base_url="http://t") as c:
        r = await c.get("/admin/ping")
    assert r.status_code == 401

@pytest.mark.asyncio
async def test_wrong_token_401(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "secret-xyz")
    async with AsyncClient(transport=ASGITransport(app=make_app()), base_url="http://t") as c:
        r = await c.get("/admin/ping", headers={"x-admin-token": "wrong"})
    assert r.status_code == 401

@pytest.mark.asyncio
async def test_correct_token_200(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "secret-xyz")
    async with AsyncClient(transport=ASGITransport(app=make_app()), base_url="http://t") as c:
        r = await c.get("/admin/ping", headers={"x-admin-token": "secret-xyz"})
    assert r.status_code == 200

@pytest.mark.asyncio
async def test_env_unset_fail_closed(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "")
    from app.config import get_settings
    get_settings.cache_clear()
    async with AsyncClient(transport=ASGITransport(app=make_app()), base_url="http://t") as c:
        r = await c.get("/admin/ping", headers={"x-admin-token": "anything"})
    assert r.status_code == 401
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: N/A
- [ ] G-3: mypy strict + ruff clean. constant-time 비교 (`hmac.compare_digest`) 사용
- [ ] G-4: spec-14 D-3 의 X-Admin-Token + ADMIN_TOKEN env 매칭 + fail-closed 정책 1:1

## Implementation pointer

- `verify_admin_token(x_admin_token: str | None = Header(default=None, alias="X-Admin-Token"))`:
  - `settings.ADMIN_TOKEN` None or empty → 401
  - `x_admin_token` None or empty → 401
  - `hmac.compare_digest(settings.ADMIN_TOKEN, x_admin_token)` False → 401
  - 통과 시 None 반환
- ProblemDetails code = `admin_unauthorized`
