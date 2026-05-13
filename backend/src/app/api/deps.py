from fastapi import HTTPException, Request


async def verify_origin(request: Request) -> None:
    allowed: list[str] = getattr(request.app.state, "allowed_origins", [])
    origin = request.headers.get("origin") or request.headers.get("referer")
    if origin is None or not any(origin.startswith(o) for o in allowed):
        raise HTTPException(status_code=403, detail="forbidden_origin")
