import httpx
import pytest
from chromadb.api import ClientAPI
from fastapi import FastAPI
from sqlalchemy.engine import Engine
from sqlmodel import Session


def test_engine_fixture_provides_sqlite(engine: Engine) -> None:
    assert engine.url.drivername == "sqlite"


def test_session_fixture_yields_session(session: Session) -> None:
    assert session.is_active


def test_chroma_client_fixture_has_three_collections(chroma_client: ClientAPI) -> None:
    names = {col.name for col in chroma_client.list_collections()}
    assert names == {"standards", "precedents", "stats"}


def test_upstage_stub_returns_canned_response(upstage_stub: httpx.MockTransport) -> None:
    with httpx.Client(transport=upstage_stub, base_url="https://api.upstage.ai") as client:
        response = client.post("/v1/document-classification", json={})
    assert response.status_code == 200
    assert response.json()["choices"][0]["message"]["content"] == "labor_regular"


def test_app_fixture_returns_fastapi_instance(app: FastAPI) -> None:
    assert app.title == "계약돋보기 API"


@pytest.mark.asyncio
async def test_async_client_serves_healthz(async_client: httpx.AsyncClient) -> None:
    response = await async_client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
