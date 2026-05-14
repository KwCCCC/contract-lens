from __future__ import annotations

import os
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport

os.environ.setdefault("UPSTAGE_API_KEY", "stub")
os.environ.setdefault("ADMIN_TOKEN", "stub")
os.environ.setdefault("LAWSEARCH_API_KEY", "stub")
os.environ.setdefault("LIBREOFFICE_PATH", "/usr/bin/libreoffice")

from app.config import get_settings
from app.domain.seed_schemas import StandardSeed
from tests.fixtures.chroma import chroma_client  # noqa: F401
from tests.fixtures.db import engine, session  # noqa: F401
from tests.fixtures.upstage_stub import upstage_stub  # noqa: F401

_STUB_STANDARD = StandardSeed(
    id="stub",
    base_id="stub",
    contract_type="labor_regular",
    dimension_keys=["wage_weekly_rest"],
    title="t",
    text="x",
    source="https://www.law.go.kr/x",
)


@pytest.fixture(autouse=True)
def _stub_bm25_seeds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_standards",
        lambda: [_STUB_STANDARD],
    )
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_precedents", lambda: []
    )
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_stats", lambda: []
    )


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    get_settings.cache_clear()
    from app.main import create_app

    return create_app()


@pytest_asyncio.fixture
async def async_client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = ASGITransport(app=app)
    async with (
        httpx.AsyncClient(transport=transport, base_url="http://test") as client,
        app.router.lifespan_context(app),
    ):
        yield client
