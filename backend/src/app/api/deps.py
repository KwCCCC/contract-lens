import hmac
from typing import Annotated

from fastapi import Header, HTTPException, Request

from app.config import get_settings


async def verify_origin(request: Request) -> None:
    allowed: list[str] = getattr(request.app.state, "allowed_origins", [])
    origin = request.headers.get("origin") or request.headers.get("referer")
    if origin is None or not any(origin.startswith(o) for o in allowed):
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
