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


def _insert_job(
    factory: Callable[[], Session],
    *,
    status: JobStatus,
    stage: JobStage = JobStage.QUEUED,
    sha: str = "a" * 64,
    report_id: str | None = None,
    last_error_type: str | None = None,
) -> str:
    with factory() as session:
        job = Job(
            sha256=sha,
            status=status,
            current_stage=stage,
            report_id=report_id,
            completed_at=datetime.now(UTC) if status != JobStatus.QUEUED else None,
            last_error_type=last_error_type,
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


def _insert_report(factory: Callable[[], Session], report_id: str, sha: str) -> None:
    rep = _make_report(report_id)
    with factory() as session:
        session.add(
            Report(id=report_id, clean_report=rep.model_dump_json(), sha256=sha)
        )
        session.commit()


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


async def test_result_unknown_returns_404(tmp_path: Path) -> None:
    app, _, _ = _build_app(tmp_path)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get("/api/v1/jobs/no-such/result")
    assert resp.status_code == 404
    assert resp.json()["code"] == "not_found"


async def test_result_queued_returns_425(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    jid = _insert_job(factory, status=JobStatus.QUEUED, stage=JobStage.QUEUED)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get(f"/api/v1/jobs/{jid}/result")
    assert resp.status_code == 425
    assert resp.json()["code"] == "too_early"


async def test_result_running_returns_425(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    jid = _insert_job(factory, status=JobStatus.RUNNING, stage=JobStage.RETRIEVING)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get(f"/api/v1/jobs/{jid}/result")
    assert resp.status_code == 425


async def test_result_failed_returns_410_with_detail(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    jid = _insert_job(
        factory,
        status=JobStatus.FAILED,
        stage=JobStage.COMPARING,
        last_error_type="upstage_timeout",
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get(f"/api/v1/jobs/{jid}/result")
    assert resp.status_code == 410
    body = resp.json()
    assert body["code"] == "gone"
    assert "comparing" in body["detail"]
    assert "upstage_timeout" in body["detail"]


async def test_result_cancelled_returns_410(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    jid = _insert_job(factory, status=JobStatus.CANCELLED, stage=JobStage.PARSING)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get(f"/api/v1/jobs/{jid}/result")
    assert resp.status_code == 410
    assert resp.json()["detail"] == "cancelled"


async def test_result_done_report_id_returns_200_from_reports(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    sha = "b" * 64
    _insert_report(factory, "rep-1", sha)
    jid = _insert_job(
        factory,
        status=JobStatus.DONE,
        stage=JobStage.DONE,
        sha=sha,
        report_id="rep-1",
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get(f"/api/v1/jobs/{jid}/result")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == "rep-1"


async def test_result_done_optin_pending_returns_200_from_store(
    tmp_path: Path,
) -> None:
    app, factory, store = _build_app(tmp_path)
    sha = "c" * 64
    jid = _insert_job(factory, status=JobStatus.DONE, stage=JobStage.DONE, sha=sha)
    await store.put(
        PendingOptIn(
            job_id=jid,
            cache_key=sha,
            clean_report=_make_report("rep-live"),
            parties={},
            expires_at=datetime.now(UTC) + timedelta(minutes=30),
        )
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get(f"/api/v1/jobs/{jid}/result")
    assert resp.status_code == 200
    assert resp.json()["id"] == "rep-live"

    assert await store.get(jid) is not None


async def test_result_done_optin_false_returns_410(tmp_path: Path) -> None:
    app, factory, _ = _build_app(tmp_path)
    jid = _insert_job(factory, status=JobStatus.DONE, stage=JobStage.DONE)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get(f"/api/v1/jobs/{jid}/result")
    assert resp.status_code == 410
    assert resp.json()["code"] == "gone"
