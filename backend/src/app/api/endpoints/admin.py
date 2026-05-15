from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlmodel import Session, select

from app.api.deps import get_task_manager, verify_admin_token
from app.cache import repository as cache_repo
from app.db import get_session
from app.models.cost_event import CostEvent
from app.models.job import Job, JobStatus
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


class HealthRecentError(BaseModel):
    created_at: datetime
    error_type: str
    job_id: str
    mode: str
    stage: str


class HealthPerApiStat(BaseModel):
    api: str
    stage: str
    calls: int
    avg_latency_ms: float
    max_latency_ms: float
    avg_tokens_in: float
    avg_tokens_out: float
    avg_cost_usd: float
    total_cost_usd: float


class HealthSnapshotResponse(BaseModel):
    uptime_sec: int
    running_jobs: int
    total_cost_usd: float
    done_jobs: int
    cost_per_analysis_usd: float
    recent_errors: list[HealthRecentError]
    per_api_stats: list[HealthPerApiStat]


_RECENT_ERROR_LIMIT = 10


@router.get(
    "/health-snapshot",
    response_model=HealthSnapshotResponse,
    operation_id="admin_get_health_snapshot",
)
def get_health_snapshot(
    request: Request,
    session: SessionDep,
    task_manager: Annotated[TaskManager, Depends(get_task_manager)],
) -> HealthSnapshotResponse:
    kpi = cost_repo.kpi(session, running_jobs=task_manager.size())
    done_jobs_count = int(
        session.exec(select(func.count("*")).where(Job.status == JobStatus.DONE)).one()
    )
    started_at: datetime | None = getattr(request.app.state, "started_at", None)
    uptime_sec = (
        int((datetime.now(UTC) - started_at).total_seconds()) if started_at else 0
    )

    error_rows = session.exec(
        select(Job.completed_at, Job.last_error_type, Job.id, Job.source_kind, Job.current_stage)  # type: ignore[call-overload]
        .where(Job.status.in_([JobStatus.FAILED, JobStatus.CANCELLED]))  # type: ignore[attr-defined]
        .where(Job.last_error_type.is_not(None))  # type: ignore[union-attr]
        .where(Job.completed_at.is_not(None))  # type: ignore[union-attr]
        .order_by(Job.completed_at.desc())  # type: ignore[union-attr]
        .limit(_RECENT_ERROR_LIMIT)
    ).all()
    recent_errors: list[HealthRecentError] = []
    for completed_at, error_type, job_id, source_kind, stage in error_rows:
        recent_errors.append(
            HealthRecentError(
                created_at=completed_at,
                error_type=str(error_type),
                job_id=str(job_id),
                mode=str(source_kind),
                stage=stage.value if hasattr(stage, "value") else str(stage),
            )
        )

    api_rows = session.exec(
        select(  # type: ignore[call-overload]
            CostEvent.api,
            CostEvent.stage,
            func.count("*"),
            func.coalesce(func.avg(CostEvent.latency_ms), 0.0),
            func.coalesce(func.max(CostEvent.latency_ms), 0),
            func.coalesce(func.avg(CostEvent.input_tokens), 0.0),
            func.coalesce(func.avg(CostEvent.output_tokens), 0.0),
            func.coalesce(func.avg(CostEvent.cost_usd), 0.0),
            func.coalesce(func.sum(CostEvent.cost_usd), 0.0),
        ).group_by(CostEvent.api, CostEvent.stage)
    ).all()
    per_api_stats: list[HealthPerApiStat] = []
    for api, stage, calls, avg_lat, max_lat, avg_in, avg_out, avg_cost, sum_cost in api_rows:
        per_api_stats.append(
            HealthPerApiStat(
                api=str(api),
                stage=str(stage),
                calls=int(calls),
                avg_latency_ms=float(avg_lat),
                max_latency_ms=float(max_lat),
                avg_tokens_in=float(avg_in),
                avg_tokens_out=float(avg_out),
                avg_cost_usd=float(avg_cost),
                total_cost_usd=float(sum_cost),
            )
        )
    per_api_stats.sort(key=lambda s: (-s.total_cost_usd, s.api))

    return HealthSnapshotResponse(
        uptime_sec=uptime_sec,
        running_jobs=int(kpi["running_jobs"]),
        total_cost_usd=float(kpi["total_cost_usd"]),
        done_jobs=done_jobs_count,
        cost_per_analysis_usd=float(kpi["cost_per_analysis_usd"]),
        recent_errors=recent_errors,
        per_api_stats=per_api_stats,
    )


class CacheClearResponse(BaseModel):
    deleted: int = Field(..., description="삭제된 cache_entries 행 수")


@router.post(
    "/cache/clear",
    response_model=CacheClearResponse,
    operation_id="admin_clear_cache",
)
def clear_cache(session: SessionDep) -> CacheClearResponse:
    deleted = cache_repo.clear_all(session)
    session.commit()
    return CacheClearResponse(deleted=deleted)


class CacheEntryItem(BaseModel):
    sha256: str = Field(..., description="64자 sha256 hex digest")
    report_id: str = Field(..., description="매핑된 reports.id")
    hit_count: int = Field(..., description="누적 캐시 히트 수")
    created_at: datetime = Field(..., description="cache_entries.created_at (UTC)")


class CacheEntriesResponse(BaseModel):
    items: list[CacheEntryItem] = Field(
        ..., description="최근 created_at DESC 정렬, 최대 100건"
    )
    total: int = Field(..., description="cache_entries 전체 행 수")


_CACHE_ENTRIES_LIMIT = 100


@router.get(
    "/cache/entries",
    response_model=CacheEntriesResponse,
    operation_id="admin_list_cache_entries",
)
def list_cache_entries(session: SessionDep) -> CacheEntriesResponse:
    items, total = cache_repo.list_recent(session, limit=_CACHE_ENTRIES_LIMIT)
    return CacheEntriesResponse(
        items=[
            CacheEntryItem(
                sha256=e.sha256,
                report_id=e.report_id,
                hit_count=e.hit_count,
                created_at=e.created_at,
            )
            for e in items
        ],
        total=total,
    )


class CacheEntryDeleteResponse(BaseModel):
    deleted: bool = Field(
        ..., description="존재해서 삭제했으면 true, 없었으면 false (idempotent)"
    )


@router.delete(
    "/cache/entries/{sha256}",
    response_model=CacheEntryDeleteResponse,
    operation_id="admin_delete_cache_entry",
)
def delete_cache_entry(sha256: str, session: SessionDep) -> CacheEntryDeleteResponse:
    deleted = cache_repo.delete_by_sha(session, sha=sha256)
    session.commit()
    return CacheEntryDeleteResponse(deleted=deleted)
