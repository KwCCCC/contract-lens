from __future__ import annotations

import asyncio
import json
import tempfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI
from sqlmodel import Session

from app.api.endpoints import health as health_endpoint
from app.api.exceptions import register_exception_handlers
from app.api.middleware import install_middleware
from app.api.operation_id import install_operation_id
from app.api.router import api_v1
from app.chroma_init import init_collections, load_chroma_collections, verify_collections
from app.config import get_settings
from app.db import engine
from app.logging import configure_logging, get_logger
from app.services.multiagent.law_index import load_law_index
from app.services.opt_in_handler import _opt_in_sweeper
from app.services.opt_in_store import OptInStore
from app.services.retrieval.bm25_index import build_bm25_indexes
from app.services.task_manager import TaskManager
from app.sse import stage_labels  # noqa: F401 — init-time invariant assert
from app.sse.pubsub import SsePublisher

BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent  # backend/


def _resolve_seed_path(p: str) -> Path:
    path = Path(p)
    return path if path.is_absolute() else BACKEND_ROOT / path


def _make_session_factory(db_engine: object) -> object:
    def _factory() -> Session:
        return Session(db_engine)  # type: ignore[arg-type]

    return _factory


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level)
    log = get_logger("app.lifespan")

    init_collections(settings.chroma_path)
    verify_collections(settings.chroma_path)
    app.state.chroma = load_chroma_collections(settings.chroma_path)
    app.state.bm25_indexes = build_bm25_indexes()

    law_path = _resolve_seed_path(settings.multi_agent_law_articles_path)
    if law_path.exists():
        app.state.law_index = load_law_index(law_path)
    else:
        log.warning("law_articles_missing", path=str(law_path))
        app.state.law_index = None

    prec_path = _resolve_seed_path(settings.seeds_dir) / "precedents.json"
    if prec_path.exists():
        raw = json.loads(prec_path.read_text(encoding="utf-8"))
        app.state.case_no_set = frozenset(r["case_no"] for r in raw if "case_no" in r)
    else:
        log.warning("precedents_missing", path=str(prec_path))
        app.state.case_no_set = frozenset()

    app.state.started_at = datetime.now(UTC)

    sweeper_task = asyncio.create_task(_opt_in_sweeper(app))
    app.state.opt_in_sweeper_task = sweeper_task
    log.info("startup_complete", chroma_path=settings.chroma_path)

    try:
        yield
    finally:
        sweeper_task.cancel()
        with suppress(asyncio.CancelledError):
            await sweeper_task
        await app.state.task_manager.shutdown()
        log.info("shutdown_complete")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="계약돋보기 API",
        version="0.1.0",
        lifespan=lifespan,
    )

    install_middleware(
        app,
        allowed_origins=[
            o.strip() for o in settings.cors_allowed_origins.split(",") if o.strip()
        ],
        dev_localhost=settings.app_env == "development",
        allowed_origin_regex=settings.cors_allowed_origin_regex or None,
    )
    register_exception_handlers(app)

    app.state.session_factory = _make_session_factory(engine)
    app.state.task_manager = TaskManager()
    app.state.opt_in_store = OptInStore()
    app.state.sse_publisher = SsePublisher()
    app.state.upload_tmp_dir = Path(tempfile.gettempdir()) / "contract-magnifier-uploads"
    app.state.upload_tmp_dir.mkdir(parents=True, exist_ok=True)

    app.include_router(api_v1)
    app.include_router(health_endpoint.router)
    install_operation_id(app)
    return app


app = create_app()
