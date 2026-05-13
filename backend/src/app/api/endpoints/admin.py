from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.api.deps import get_task_manager, verify_admin_token
from app.db import get_session
from app.observability import cost_repo
from app.services.task_manager import TaskManager

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(verify_admin_token)],
)

SessionDep = Annotated[Session, Depends(get_session)]


class StatsResponse(BaseModel):
    running_jobs: int = Field(..., description="process 내 실행 중 task 수")
    total_cost_usd: float = Field(..., description="cost_events 누적 비용 (USD)")
    cost_per_analysis_usd: float = Field(
        ...,
        description="total_cost_usd / done jobs 수 (없으면 0.0)",
    )


@router.get(
    "/stats",
    response_model=StatsResponse,
    operation_id="admin_get_stats",
)
def get_stats(
    session: SessionDep,
    task_manager: Annotated[TaskManager, Depends(get_task_manager)],
) -> StatsResponse:
    payload = cost_repo.kpi(session, running_jobs=task_manager.size())
    return StatsResponse(
        running_jobs=int(payload["running_jobs"]),
        total_cost_usd=float(payload["total_cost_usd"]),
        cost_per_analysis_usd=float(payload["cost_per_analysis_usd"]),
    )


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


class RecentErrorItem(BaseModel):
    error_type: str = Field(..., description="error_type (ErrorCode StrEnum value 만)")
    count: int = Field(..., description="window 내 발생 횟수")
    last_at: datetime = Field(..., description="가장 최근 발생 시각 (UTC)")


class RecentErrorsResponse(BaseModel):
    items: list[RecentErrorItem] = Field(
        ..., description="최근 5분 내 jobs.last_error_type 분포 (count desc → last_at desc)"
    )


@router.get(
    "/recent-errors",
    response_model=RecentErrorsResponse,
    operation_id="admin_get_recent_errors",
)
def get_recent_errors(session: SessionDep) -> RecentErrorsResponse:
    items = cost_repo.recent_errors(session)
    return RecentErrorsResponse(
        items=[
            RecentErrorItem(
                error_type=str(it["error_type"]),
                count=int(it["count"]),
                last_at=it["last_at"],
            )
            for it in items
        ]
    )
