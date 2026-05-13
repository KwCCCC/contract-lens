from __future__ import annotations

import asyncio
import hashlib
import io
from collections.abc import Callable, Coroutine
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlmodel import Session, SQLModel, create_engine

from app.api.exceptions import register_exception_handlers
from app.api.schemas.report import ReportResponse, RiskSummary
from app.models.cache_entry import CacheEntry
from app.models.report import Report
from app.services.opt_in_store import OptInStore
from app.services.retrieval import ChromaCollections
from app.services.retrieval.bm25_index import Bm25Indexes
from app.services.task_manager import TaskManager
from app.sse.pubsub import SsePublisher


def _bare_report_json() -> tuple[str, str]:
    rep = ReportResponse(
        id="rep-tier1",
        created_at=datetime(2026, 5, 13, tzinfo=UTC),
        contract_type_label="근로계약서 (정규직)",
        risk_summary=RiskSummary(
            level="low",
            total_clauses=0,
            red_count=0,
            amber_count=0,
            green_count=0,
            score=0,
            lawyer_cta=False,
        ),
        clauses=[],
    )
    return rep.id, rep.model_dump_json()


class _FakeChromaCollection:
    def query(self, **_kwargs: Any) -> dict[str, Any]:
        return {"ids": [[]], "metadatas": [[]], "documents": [[]]}


def _empty_chroma() -> ChromaCollections:
    return ChromaCollections(
        standards=_FakeChromaCollection(),
        precedents=_FakeChromaCollection(),
        stats=_FakeChromaCollection(),
    )


def _empty_bm25() -> Bm25Indexes:
    return Bm25Indexes()


def _make_session_factory(tmp_path: Path) -> Callable[[], Session]:
    engine = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(engine)

    def _factory() -> Session:
        return Session(engine)

    return _factory


def _build_app(
    tmp_path: Path,
    *,
    sha_for_hit: str | None = None,
    cached_report_id: str | None = None,
    cached_report_json: str | None = None,
    capture_pipeline: list[tuple[str, Path, str]] | None = None,
) -> tuple[FastAPI, Callable[[], Session]]:
    from app.api.endpoints import jobs as jobs_mod
    from app.api.endpoints.jobs import router as jobs_router

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(jobs_router, prefix="/api/v1")

    session_factory = _make_session_factory(tmp_path)
    if sha_for_hit and cached_report_id and cached_report_json:
        with session_factory() as session:
            session.add(
                Report(
                    id=cached_report_id,
                    sha256=sha_for_hit,
                    clean_report=cached_report_json,
                )
            )
            session.add(
                CacheEntry(sha256=sha_for_hit, report_id=cached_report_id, hit_count=0)
            )
            session.commit()

    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()

    app.state.session_factory = session_factory
    app.state.task_manager = TaskManager()
    app.state.opt_in_store = OptInStore()
    app.state.sse_publisher = SsePublisher()
    app.state.bm25_indexes = _empty_bm25()
    app.state.chroma = _empty_chroma()
    app.state.upload_tmp_dir = upload_dir

    captured = capture_pipeline if capture_pipeline is not None else []

    def _stub_run_pipeline(
        job_id: str,
        tmp_path_arg: Path,
        cache_key: str,
        **_kwargs: Any,
    ) -> Coroutine[Any, Any, None]:
        captured.append((job_id, tmp_path_arg, cache_key))

        async def _noop() -> None:
            await asyncio.sleep(3600)

        return _noop()

    setattr(jobs_mod, "run_pipeline", _stub_run_pipeline)  # noqa: B010
    return app, session_factory


@pytest.fixture(autouse=True)
def _restore_run_pipeline() -> Any:
    from app.api.endpoints import jobs as jobs_mod
    from app.services import pipeline as pipeline_mod

    yield
    setattr(jobs_mod, "run_pipeline", pipeline_mod.run_pipeline)  # noqa: B010


async def test_tier1_hit_returns_200_inline(tmp_path: Path) -> None:
    rep_id, rep_json = _bare_report_json()
    payload = b"%PDF-1.4 sample"
    sha = hashlib.sha256(payload).hexdigest()
    app, factory = _build_app(
        tmp_path,
        sha_for_hit=sha,
        cached_report_id=rep_id,
        cached_report_json=rep_json,
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(
            "/api/v1/jobs",
            files={"file": ("sample.pdf", io.BytesIO(payload), "application/pdf")},
            data={"consent_acknowledged": "true"},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "done"
    assert body["report_id"] == rep_id
    assert body["report"]["id"] == rep_id
    with factory() as session:
        entry = session.get(CacheEntry, sha)
        assert entry is not None
        assert entry.hit_count == 1


async def test_tier2_miss_returns_202_with_job_id(tmp_path: Path) -> None:
    captured: list[tuple[str, Path, str]] = []
    app, _factory = _build_app(tmp_path, capture_pipeline=captured)
    payload = b"%PDF-1.4 unique" + b"x" * 16
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(
            "/api/v1/jobs",
            files={"file": ("u.pdf", io.BytesIO(payload), "application/pdf")},
            data={"consent_acknowledged": "true"},
        )
    assert resp.status_code == 202, resp.text
    body = resp.json()
    assert body["status"] == "queued"
    assert body["report_id"] is None
    assert body["report"] is None
    assert len(captured) == 1
    job_id, tmp_arg, _cache_key = captured[0]
    assert job_id == body["job_id"]
    assert tmp_arg.exists()


async def test_consent_false_returns_422_validation(tmp_path: Path) -> None:
    app, _factory = _build_app(tmp_path)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(
            "/api/v1/jobs",
            files={"file": ("u.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
            data={"consent_acknowledged": "false"},
        )
    assert resp.status_code == 422
    assert resp.headers["content-type"].startswith("application/problem+json")
    body = resp.json()
    assert body["code"] == "validation_error"


async def test_unsupported_extension_returns_422_unsupported_format(
    tmp_path: Path,
) -> None:
    app, _factory = _build_app(tmp_path)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(
            "/api/v1/jobs",
            files={"file": ("bad.txt", io.BytesIO(b"plain"), "text/plain")},
            data={"consent_acknowledged": "true"},
        )
    assert resp.status_code == 422
    body = resp.json()
    assert body["code"] == "unsupported_format"


async def test_tmp_cleanup_on_internal_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, _factory = _build_app(tmp_path)

    def _boom(*_a: Any, **_kw: Any) -> Any:
        raise RuntimeError("boom")

    monkeypatch.setattr("app.api.endpoints.jobs.lookup_cache", _boom)
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://t") as c:
        resp = await c.post(
            "/api/v1/jobs",
            files={"file": ("u.pdf", io.BytesIO(b"%PDF-1.4 x"), "application/pdf")},
            data={"consent_acknowledged": "true"},
        )
    assert resp.status_code == 500
    upload_dir = tmp_path / "uploads"
    assert list(upload_dir.iterdir()) == []


async def test_unsupported_format_payload_does_not_leak_tmp(tmp_path: Path) -> None:
    app, _factory = _build_app(tmp_path)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(
            "/api/v1/jobs",
            files={"file": ("bad.txt", io.BytesIO(b"x"), "text/plain")},
            data={"consent_acknowledged": "true"},
        )
    assert resp.status_code == 422
    upload_dir = tmp_path / "uploads"
    # rejected before _stream_and_hash → upload dir 비어있어야 함
    assert list(upload_dir.iterdir()) == []


