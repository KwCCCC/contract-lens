import hmac
import re
from pathlib import Path
from typing import Annotated, cast

from fastapi import Header, HTTPException, Request

from app.config import get_settings
from app.services.opt_in_store import OptInStore
from app.services.pipeline import SessionFactory
from app.services.retrieval import ChromaCollections
from app.services.retrieval.bm25_index import Bm25Indexes
from app.services.task_manager import TaskManager
from app.sse.pubsub import SsePublisher


async def verify_origin(request: Request) -> None:
    allowed: list[str] = getattr(request.app.state, "allowed_origins", [])
    regex: str | None = getattr(request.app.state, "allowed_origin_regex", None)
    origin = request.headers.get("origin") or request.headers.get("referer")
    if origin is None:
        raise HTTPException(status_code=403, detail="forbidden_origin")
    if any(origin.startswith(o) for o in allowed):
        return
    if regex and re.match(regex, origin):
        return
    raise HTTPException(status_code=403, detail="forbidden_origin")


async def verify_admin_token(
    x_admin_token: Annotated[str | None, Header(alias="X-Admin-Token")] = None,
) -> None:
    expected = get_settings().admin_token
    if not expected:
        raise HTTPException(status_code=401, detail="admin_unauthorized")
    if not x_admin_token:
        raise HTTPException(status_code=401, detail="admin_unauthorized")
    if not hmac.compare_digest(expected, x_admin_token):
        raise HTTPException(status_code=401, detail="admin_unauthorized")


def get_session_factory(request: Request) -> SessionFactory:
    return cast(SessionFactory, request.app.state.session_factory)


def get_task_manager(request: Request) -> TaskManager:
    return cast(TaskManager, request.app.state.task_manager)


def get_opt_in_store(request: Request) -> OptInStore:
    return cast(OptInStore, request.app.state.opt_in_store)


def get_publisher(request: Request) -> SsePublisher:
    return cast(SsePublisher, request.app.state.sse_publisher)


def get_bm25(request: Request) -> Bm25Indexes:
    return cast(Bm25Indexes, request.app.state.bm25_indexes)


def get_chroma(request: Request) -> ChromaCollections:
    return cast(ChromaCollections, request.app.state.chroma)


def get_upload_tmp_dir(request: Request) -> Path:
    return cast(Path, request.app.state.upload_tmp_dir)


def get_law_index(request: Request) -> object:
    return getattr(request.app.state, "law_index", None)


def get_case_no_set(request: Request) -> frozenset[str]:
    return cast(frozenset[str], getattr(request.app.state, "case_no_set", frozenset()))
