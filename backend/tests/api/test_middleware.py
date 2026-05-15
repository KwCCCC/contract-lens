import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.deps import verify_origin
from app.api.middleware import install_middleware


def make_app(
    origins: list[str], *, allowed_origin_regex: str | None = None
) -> FastAPI:
    app = FastAPI()
    install_middleware(
        app, allowed_origins=origins, allowed_origin_regex=allowed_origin_regex
    )

    @app.get("/ping", dependencies=[Depends(verify_origin)])
    def _p() -> dict[str, bool]:
        return {"ok": True}

    return app


@pytest.mark.asyncio
async def test_cors_preflight_allowed() -> None:
    app = make_app(["http://localhost:3000"])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.options(
            "/ping",
            headers={
                "origin": "http://localhost:3000",
                "access-control-request-method": "GET",
            },
        )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "POST" in r.headers["access-control-allow-methods"]
    assert "x-admin-token" in r.headers["access-control-allow-headers"].lower()


@pytest.mark.asyncio
async def test_cors_disallowed_origin() -> None:
    app = make_app(["http://localhost:3000"])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.options(
            "/ping",
            headers={
                "origin": "http://evil.com",
                "access-control-request-method": "GET",
            },
        )
    assert "access-control-allow-origin" not in {k.lower(): v for k, v in r.headers.items()}


@pytest.mark.asyncio
async def test_verify_origin_blocks_missing_header() -> None:
    app = make_app(["http://localhost:3000"])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/ping")
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_cors_regex_origin_allowed() -> None:
    app = make_app(
        ["https://prod.example.com"],
        allowed_origin_regex=r"^https://app-[a-z0-9]+\.vercel\.app$",
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        preflight = await c.options(
            "/ping",
            headers={
                "origin": "https://app-abc123.vercel.app",
                "access-control-request-method": "GET",
            },
        )
        get = await c.get(
            "/ping",
            headers={"origin": "https://app-abc123.vercel.app"},
        )
    assert preflight.status_code == 200
    assert (
        preflight.headers["access-control-allow-origin"]
        == "https://app-abc123.vercel.app"
    )
    assert get.status_code == 200


@pytest.mark.asyncio
async def test_cors_regex_origin_blocks_non_matching() -> None:
    app = make_app(
        ["https://prod.example.com"],
        allowed_origin_regex=r"^https://app-[a-z0-9]+\.vercel\.app$",
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(
            "/ping",
            headers={"origin": "https://other.vercel.app"},
        )
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_request_id_echo() -> None:
    app = make_app(["http://localhost:3000"])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get(
            "/ping",
            headers={"origin": "http://localhost:3000", "x-request-id": "rid-123"},
        )
    assert r.headers.get("x-request-id") == "rid-123"
