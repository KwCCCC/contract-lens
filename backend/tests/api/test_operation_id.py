from __future__ import annotations

import re

from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute

from app.api.operation_id import install_operation_id


def _make_router() -> APIRouter:
    r = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])

    @r.post("/")
    def create() -> None: ...

    @r.get("/{job_id}/events")
    def list_events() -> None: ...

    @r.post("/{job_id}/cancel")
    def cancel() -> None: ...

    return r


def test_generate_post_root() -> None:
    app = FastAPI()
    app.include_router(_make_router())
    install_operation_id(app)
    op_ids = {
        r.operation_id for r in app.routes if isinstance(r, APIRoute) and r.operation_id
    }
    assert "jobs_create" in op_ids
    assert "jobs_list_events" in op_ids
    assert "jobs_cancel" in op_ids


def test_snake_case_only() -> None:
    app = FastAPI()
    app.include_router(_make_router())
    install_operation_id(app)
    for r in app.routes:
        if isinstance(r, APIRoute) and r.operation_id:
            assert re.match(r"^[a-z][a-z0-9_]*$", r.operation_id), r.operation_id
