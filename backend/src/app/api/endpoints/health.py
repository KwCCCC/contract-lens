from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/healthz", operation_id="health_check")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
