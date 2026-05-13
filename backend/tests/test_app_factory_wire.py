from __future__ import annotations

import pytest
from fastapi.routing import APIRoute
from httpx import ASGITransport, AsyncClient
from starlette.routing import Route

from app.main import create_app
from app.services.opt_in_store import OptInStore
from app.services.task_manager import TaskManager
from app.sse.pubsub import SsePublisher


def _route_paths(app_routes: list[object]) -> set[str]:
    paths: set[str] = set()
    for r in app_routes:
        if isinstance(r, APIRoute | Route):
            paths.add(r.path)
    return paths


def test_all_routers_included() -> None:
    app = create_app()
    paths = _route_paths(list(app.routes))
    expected = {
        "/api/v1/jobs",
        "/api/v1/jobs/{job_id}/events",
        "/api/v1/jobs/{job_id}/cancel",
        "/api/v1/jobs/{job_id}/opt-in",
        "/api/v1/jobs/{job_id}/result",
        "/api/v1/reports/{report_id}",
        "/api/v1/samples",
        "/api/v1/samples/{sample_id}",
        "/api/v1/admin/stats",
        "/api/v1/admin/cost-distribution",
        "/api/v1/admin/per-api-stats",
        "/api/v1/admin/recent-errors",
        "/api/v1/config",
        "/healthz",
    }
    assert expected <= paths, f"missing: {expected - paths}"


def test_stage_labels_invariant_holds() -> None:
    from app.models.job import JobStage
    from app.sse.stage_labels import STAGE_LABELS

    assert set(STAGE_LABELS.keys()) == set(JobStage)


def test_task_manager_singleton_in_app_state() -> None:
    app = create_app()
    assert isinstance(app.state.task_manager, TaskManager)


def test_opt_in_store_singleton_in_app_state() -> None:
    app = create_app()
    assert isinstance(app.state.opt_in_store, OptInStore)


def test_sse_publisher_singleton_in_app_state() -> None:
    app = create_app()
    assert isinstance(app.state.sse_publisher, SsePublisher)


def test_session_factory_in_app_state() -> None:
    app = create_app()
    factory = app.state.session_factory
    assert callable(factory)
    session = factory()
    session.close()


def test_upload_tmp_dir_exists() -> None:
    app = create_app()
    p = app.state.upload_tmp_dir
    assert p.exists()
    assert p.is_dir()


def test_exception_handlers_registered() -> None:
    app = create_app()
    from app.api.exceptions import ProblemException

    assert ProblemException in app.exception_handlers


def test_operation_ids_generated() -> None:
    app = create_app()
    op_ids = [
        r.operation_id
        for r in app.routes
        if isinstance(r, APIRoute) and r.operation_id
    ]
    assert len(op_ids) > 0
    assert len(set(op_ids)) == len(op_ids), "operation_id duplicates"


@pytest.mark.asyncio
async def test_health_endpoint_through_full_stack() -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
