from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlmodel import Session, SQLModel, create_engine

from app.api.exceptions import register_exception_handlers
from app.api.schemas.report import ReportResponse, RiskSummary
from app.models.report import Report


def _make_session_factory(tmp_path: Path) -> Callable[[], Session]:
    engine = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(engine)

    def _factory() -> Session:
        return Session(engine)

    return _factory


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


def _build_app(tmp_path: Path) -> tuple[FastAPI, Callable[[], Session]]:
    from app.api.endpoints.reports import router as reports_router

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(reports_router, prefix="/api/v1")

    factory = _make_session_factory(tmp_path)
    app.state.session_factory = factory
    return app, factory


async def test_get_report_unknown_returns_404(tmp_path: Path) -> None:
    app, _ = _build_app(tmp_path)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get("/api/v1/reports/no-such")
    assert resp.status_code == 404
    assert resp.json()["code"] == "not_found"


async def test_get_report_returns_report_response(tmp_path: Path) -> None:
    app, factory = _build_app(tmp_path)
    rep = _make_report("rep-1")
    with factory() as session:
        session.add(
            Report(id="rep-1", clean_report=rep.model_dump_json(), sha256="a" * 64)
        )
        session.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        resp = await c.get("/api/v1/reports/rep-1")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == "rep-1"
    assert "risk_summary" in body
    assert "clauses" in body
