from __future__ import annotations

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel

from app.api.exceptions import ProblemException, problem, register_exception_handlers
from app.services.classify import NoClausesError
from app.upstage.errors import (
    ErrorCode,
    UpstageNetworkError,
    UpstageQuotaError,
    UpstageSchemaMismatch,
)


def _make_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/raise/no-clauses")
    def _r1() -> None:
        raise NoClausesError("조항 0건")

    @app.get("/raise/quota")
    def _r2() -> None:
        raise UpstageQuotaError("quota exceeded")

    @app.get("/raise/schema")
    def _r3() -> None:
        raise UpstageSchemaMismatch("schema mismatch")

    @app.get("/raise/network")
    def _r4() -> None:
        raise UpstageNetworkError("connection reset")

    @app.get("/raise/problem")
    def _r5() -> None:
        raise problem(
            404,
            code=ErrorCode.INTERNAL_ERROR,
            title="찾을 수 없음",
            detail="unknown id",
        )

    @app.get("/raise/boom")
    def _r6() -> None:
        raise RuntimeError("oops")

    class _Body(BaseModel):
        n: int

    @app.post("/validate")
    def _r7(body: _Body) -> dict[str, int]:
        return {"n": body.n}

    return app


@pytest.fixture
def client() -> AsyncClient:
    transport = ASGITransport(app=_make_app())
    return AsyncClient(transport=transport, base_url="http://t")


async def test_no_clauses_returns_422_problem(client: AsyncClient) -> None:
    async with client as c:
        resp = await c.get("/raise/no-clauses")
    assert resp.status_code == 422
    assert resp.headers["content-type"].startswith("application/problem+json")
    payload = resp.json()
    assert payload["code"] == "analysis_no_clauses"
    assert payload["status"] == 422
    assert payload["instance"] == "/raise/no-clauses"
    assert payload["detail"] == "조항 0건"


async def test_upstage_quota_returns_503(client: AsyncClient) -> None:
    async with client as c:
        resp = await c.get("/raise/quota")
    assert resp.status_code == 503
    assert resp.headers["content-type"].startswith("application/problem+json")
    payload = resp.json()
    assert payload["code"] == "quota_exceeded"
    assert payload["status"] == 503


async def test_upstage_schema_returns_502(client: AsyncClient) -> None:
    async with client as c:
        resp = await c.get("/raise/schema")
    assert resp.status_code == 502
    payload = resp.json()
    assert payload["code"] == "schema_mismatch"


async def test_upstage_network_returns_502(client: AsyncClient) -> None:
    async with client as c:
        resp = await c.get("/raise/network")
    assert resp.status_code == 502
    payload = resp.json()
    assert payload["code"] == "upstage_network_error"


async def test_problem_exception_passes_status_and_code(client: AsyncClient) -> None:
    async with client as c:
        resp = await c.get("/raise/problem")
    assert resp.status_code == 404
    payload = resp.json()
    assert payload["status"] == 404
    assert payload["detail"] == "unknown id"
    assert payload["instance"] == "/raise/problem"


async def test_validation_error_returns_422_problem(client: AsyncClient) -> None:
    async with client as c:
        resp = await c.post("/validate", json={"n": "not-an-int"})
    assert resp.status_code == 422
    assert resp.headers["content-type"].startswith("application/problem+json")
    payload = resp.json()
    assert payload["code"] == "validation_error"


async def test_unhandled_exception_returns_500(client: AsyncClient) -> None:
    transport = ASGITransport(app=_make_app(), raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://t") as c:
        resp = await c.get("/raise/boom")
    assert resp.status_code == 500
    payload = resp.json()
    assert payload["code"] == "internal_error"
    assert "oops" not in str(payload)


def test_problem_exception_carries_problem_details() -> None:
    exc = problem(
        410,
        code=ErrorCode.INTERNAL_ERROR,
        title="없음",
        detail="gone",
    )
    assert isinstance(exc, ProblemException)
    assert exc.status_code == 410
    assert exc.problem.code == ErrorCode.INTERNAL_ERROR
    assert exc.problem.status == 410
