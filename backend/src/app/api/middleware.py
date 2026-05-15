import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex
        request.state.request_id = rid
        response = await call_next(request)
        response.headers["x-request-id"] = rid
        return response


def install_middleware(
    app: FastAPI,
    allowed_origins: list[str],
    *,
    dev_localhost: bool = False,
    allowed_origin_regex: str | None = None,
) -> None:
    app.state.allowed_origins = list(allowed_origins)
    if allowed_origin_regex:
        regex = allowed_origin_regex
    elif dev_localhost:
        regex = r"^http://(localhost|127\.0\.0\.1):\d+$"
    else:
        regex = None
    app.state.allowed_origin_regex = regex
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(allowed_origins),
        allow_origin_regex=regex,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["content-type", "x-admin-token", "x-request-id"],
        expose_headers=["x-request-id"],
        max_age=600,
    )
    app.add_middleware(RequestIdMiddleware)
