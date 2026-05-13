from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.api.deps import verify_admin_token
from app.db import get_session
from app.observability import cost_repo

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(verify_admin_token)],
)

SessionDep = Annotated[Session, Depends(get_session)]


class CostDistributionItem(BaseModel):
    api: str = Field(..., description="Upstage API 정식 이름 (snake_case)")
    cost_usd: float = Field(..., description="해당 API 누적 비용 (USD)")


class CostDistributionResponse(BaseModel):
    items: list[CostDistributionItem] = Field(
        ..., description="Upstage 4 API 비용 분포 (donut chart 소스, 항상 4 row)"
    )


class PerApiStatItem(BaseModel):
    api: str = Field(..., description="Upstage API 정식 이름 (snake_case)")
    count: int = Field(..., description="호출 횟수")
    avg_latency_ms: float = Field(..., description="평균 latency (ms)")
    sum_cost_usd: float = Field(..., description="누적 비용 (USD)")


class PerApiStatsResponse(BaseModel):
    items: list[PerApiStatItem] = Field(
        ..., description="Upstage 4 API 통계 (count desc → api asc)"
    )


@router.get(
    "/cost-distribution",
    response_model=CostDistributionResponse,
    operation_id="admin_get_cost_distribution",
)
def get_cost_distribution(session: SessionDep) -> CostDistributionResponse:
    items = cost_repo.distribution(session)
    return CostDistributionResponse(
        items=[
            CostDistributionItem(api=str(it["api"]), cost_usd=float(it["cost_usd"]))
            for it in items
        ]
    )


@router.get(
    "/per-api-stats",
    response_model=PerApiStatsResponse,
    operation_id="admin_get_per_api_stats",
)
def get_per_api_stats(session: SessionDep) -> PerApiStatsResponse:
    items = cost_repo.per_api_stats(session)
    return PerApiStatsResponse(
        items=[
            PerApiStatItem(
                api=str(it["api"]),
                count=int(it["count"]),
                avg_latency_ms=float(it["avg_latency_ms"]),
                sum_cost_usd=float(it["sum_cost_usd"]),
            )
            for it in items
        ]
    )
