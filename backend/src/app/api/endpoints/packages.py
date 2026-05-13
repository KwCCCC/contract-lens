from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.services.package import TTL, create_package_token

router = APIRouter(prefix="/packages", tags=["packages"])


class OrderRequest(BaseModel):
    package_kind: Literal["labor_grievance"]


class OrderResponse(BaseModel):
    package_token: str
    expires_in_seconds: int


@router.post("/orders", response_model=OrderResponse, status_code=201)
def create_order(body: OrderRequest) -> OrderResponse:
    token = create_package_token()
    return OrderResponse(
        package_token=token,
        expires_in_seconds=int(TTL.total_seconds()),
    )
