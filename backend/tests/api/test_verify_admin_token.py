from __future__ import annotations

import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.deps import verify_admin_token
from app.config import get_settings


def _make_app() -> FastAPI:
    app = FastAPI()

    @app.get("/admin/ping", dependencies=[Depends(verify_admin_token)])
    def _p() -> dict[str, bool]:
        return {"ok": True}

    return app


@pytest.mark.asyncio
async def test_missing_header_401(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "secret-xyz")
    get_settings.cache_clear()
    async with AsyncClient(
        transport=ASGITransport(app=_make_app()), base_url="http://t"
    ) as c:
        r = await c.get("/admin/ping")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_wrong_token_401(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "secret-xyz")
    get_settings.cache_clear()
    async with AsyncClient(
        transport=ASGITransport(app=_make_app()), base_url="http://t"
    ) as c:
        r = await c.get("/admin/ping", headers={"x-admin-token": "wrong"})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_correct_token_200(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "secret-xyz")
    get_settings.cache_clear()
    async with AsyncClient(
        transport=ASGITransport(app=_make_app()), base_url="http://t"
    ) as c:
        r = await c.get("/admin/ping", headers={"x-admin-token": "secret-xyz"})
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_env_unset_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_TOKEN", "")
    get_settings.cache_clear()
    async with AsyncClient(
        transport=ASGITransport(app=_make_app()), base_url="http://t"
    ) as c:
        r = await c.get("/admin/ping", headers={"x-admin-token": "anything"})
    assert r.status_code == 401
