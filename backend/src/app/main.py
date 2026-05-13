from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.routing import APIRoute

from app.api.endpoints import health as health_endpoint
from app.api.router import api_v1
from app.chroma_init import init_collections, verify_collections
from app.config import get_settings
from app.logging import configure_logging, get_logger
from app.services.retrieval.bm25_index import build_bm25_indexes


def _operation_id(route: APIRoute) -> str:
    return route.operation_id or route.name


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level)
    log = get_logger("app.lifespan")

    init_collections(settings.chroma_path)
    verify_collections(settings.chroma_path)
    _app.state.bm25_indexes = build_bm25_indexes()
    log.info("startup_complete", chroma_path=settings.chroma_path)

    yield

    log.info("shutdown_complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title="계약돋보기 API",
        version="0.1.0",
        lifespan=lifespan,
        generate_unique_id_function=_operation_id,
    )
    app.include_router(api_v1)
    app.include_router(health_endpoint.router)
    return app


app = create_app()
