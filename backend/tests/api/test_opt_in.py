from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlmodel import Session, SQLModel, create_engine

from app.api.exceptions import register_exception_handlers
from app.api.schemas.report import ReportResponse, RiskSummary
from app.models.job import Job, JobStage, JobStatus
from app.models.report import Report
from app.services.opt_in_store import OptInStore, PendingOptIn


def _make_session_factory(tmp_path: Path) -> Callable[[], Session]:
    engine = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(engine)

    def _factory() -> Session:
        return Session(engine)

    return _factory


def _insert_done_job(
    factory: Callable[[], Session],
    *,
    sha: str = "a" * 64,
    opt_in: bool | None = None,
) -> str:
    with factory() as session:
        job = Job(
            sha256=sha,
            status=JobStatus.DONE,
            current_stage=JobStage.DONE,
            opt_in=opt_in,
            completed_at=datetime.now(UTC),
        )
        session.add(job)
        session.commit()
        session.refresh(job)
        return job.id


def _make_report(report_id: str = "rep-x") -> ReportResponse:
    return ReportResponse(
        id=report_id,
        created_at=datetime.now(UTC),
        contract_type_label=None,
        risk_summary=RiskSummary(
            level="low",
            total_clauses=0,
            red_count=0,
            amber_count=0,
            green_count=0,
            score=100,
            lawyer_cta=False,
        ),
        clauses=[],
    )


def _make_entry(
    job_id: str,
    *,
    cache_key: str = "a" * 64,
    report_id: str = "rep-x",
) -> PendingOptIn:
    return PendingOptIn(
        job_id=job_id,
        cache_key=cache_key,
        clean_report=_make_report(report_id),
        parties={},
        expires_at=datetime.now(UTC) + timedelta(minutes=30),
    )


def _build_app(
    tmp_path: Path,
) -> tuple[FastAPI, Callable[[], Session], OptInStore]:
    from app.api.endpoints.jobs import router as jobs_router

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(jobs_router, prefix="/api/v1")

    factory = _make_session_factory(tmp_path)
    store = OptInStore()
    app.state.session_factory = factory
    app.state.opt_in_store = store
    return app, factory, store


async def test_opt_in_unknown_returns_404(tmp_path: Path) -> None:
    app, _, _ = _build_app(tmp_path)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(
            "/api/v1/jobs/no-such/opt-in",
            json={"opt_in": True},
        )
    assert resp.status_code == 404
    body = resp.json()
    assert body["code"] == "not_found"


async def test_opt_in_true_with_entry_persists_and_returns_200(
    tmp_path: Path,
) -> None:
    app, factory, store = _build_app(tmp_path)
    sha = "b" * 64
    job_id = _insert_done_job(factory, sha=sha, opt_in=None)
    await store.put(_make_entry(job_id, cache_key=sha, report_id="rep-1"))

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(
            f"/api/v1/jobs/{job_id}/opt-in",
            json={"opt_in": True},
        )
    assert resp.status_code == 200

    with factory() as session:
        job = session.get(Job, job_id)
        assert job is not None
        assert job.opt_in is True
        assert job.report_id == "rep-1"
        assert session.get(Report, "rep-1") is not None
    assert await store.get(job_id) is None


async def test_opt_in_true_without_entry_returns_410(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    job_id = _insert_done_job(factory, opt_in=None)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(
            f"/api/v1/jobs/{job_id}/opt-in",
            json={"opt_in": True},
        )
    assert resp.status_code == 410
    body = resp.json()
    assert body["code"] == "gone"
    assert "done" in (body.get("detail") or "")


async def test_opt_in_false_returns_200_and_marks_zero(tmp_path: Path) -> None:
    app, factory, store = _build_app(tmp_path)
    sha = "c" * 64
    job_id = _insert_done_job(factory, sha=sha, opt_in=None)
    await store.put(_make_entry(job_id, cache_key=sha))

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(
            f"/api/v1/jobs/{job_id}/opt-in",
            json={"opt_in": False},
        )
    assert resp.status_code == 200

    with factory() as session:
        job = session.get(Job, job_id)
        assert job is not None
        assert job.opt_in is False
    assert await store.get(job_id) is None


async def test_opt_in_false_idempotent_double_call(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    job_id = _insert_done_job(factory, opt_in=None)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r1 = await c.post(f"/api/v1/jobs/{job_id}/opt-in", json={"opt_in": False})
        r2 = await c.post(f"/api/v1/jobs/{job_id}/opt-in", json={"opt_in": False})
    assert r1.status_code == 200
    assert r2.status_code == 200

    with factory() as session:
        job = session.get(Job, job_id)
        assert job is not None
        assert job.opt_in is False


async def test_opt_in_body_extra_field_returns_422(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    job_id = _insert_done_job(factory, opt_in=None)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.post(
            f"/api/v1/jobs/{job_id}/opt-in",
            json={"opt_in": True, "consent_acknowledged": True},
        )
    assert resp.status_code == 422
    assert resp.json()["code"] == "validation_error"
