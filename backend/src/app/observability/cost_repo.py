from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func
from sqlmodel import Session, select

from app.models.cost_event import CostEvent
from app.models.job import Job, JobStatus

CANONICAL_APIS: tuple[str, ...] = (
    "document_parse",
    "information_extraction",
    "solar_pro_3",
)

_SHORT_TO_CANONICAL: dict[str, str] = {
    "parse": "document_parse",
    "extract": "information_extraction",
    "chat": "solar_pro_3",
    "embed": "solar_pro_3",
}


def _canonicalize(raw_api: str) -> str | None:
    if raw_api in CANONICAL_APIS:
        return raw_api
    return _SHORT_TO_CANONICAL.get(raw_api)


def distribution(session: Session) -> list[dict[str, Any]]:
    rows = session.exec(
        select(CostEvent.api, func.coalesce(func.sum(CostEvent.cost_usd), 0.0)).group_by(
            CostEvent.api
        )
    ).all()

    totals: dict[str, float] = {api: 0.0 for api in CANONICAL_APIS}
    for raw_api, raw_sum in rows:
        canonical = _canonicalize(raw_api)
        if canonical is None:
            continue
        totals[canonical] += float(raw_sum)

    items: list[dict[str, Any]] = [
        {"api": api, "cost_usd": totals[api]} for api in CANONICAL_APIS
    ]
    items.sort(key=lambda it: float(it["cost_usd"]), reverse=True)
    return items


def per_api_stats(session: Session) -> list[dict[str, Any]]:
    rows = session.exec(
        select(
            CostEvent.api,
            func.count("*"),
            func.coalesce(func.sum(CostEvent.latency_ms), 0),
            func.coalesce(func.sum(CostEvent.cost_usd), 0.0),
        ).group_by(CostEvent.api)
    ).all()

    counts: dict[str, int] = {api: 0 for api in CANONICAL_APIS}
    latency_sums: dict[str, int] = {api: 0 for api in CANONICAL_APIS}
    cost_sums: dict[str, float] = {api: 0.0 for api in CANONICAL_APIS}

    for raw_api, raw_count, raw_lat_sum, raw_cost_sum in rows:
        canonical = _canonicalize(raw_api)
        if canonical is None:
            continue
        counts[canonical] += int(raw_count)
        latency_sums[canonical] += int(raw_lat_sum)
        cost_sums[canonical] += float(raw_cost_sum)

    items: list[dict[str, Any]] = []
    for api in CANONICAL_APIS:
        c = counts[api]
        avg = float(latency_sums[api]) / c if c > 0 else 0.0
        items.append(
            {
                "api": api,
                "count": c,
                "avg_latency_ms": avg,
                "sum_cost_usd": cost_sums[api],
            }
        )

    items.sort(key=lambda it: (-int(it["count"]), str(it["api"])))
    return items


def kpi(session: Session, *, running_jobs: int) -> dict[str, Any]:
    total_cost = (
        session.exec(select(func.coalesce(func.sum(CostEvent.cost_usd), 0.0))).one()
    )
    total_cost_usd = float(total_cost)
    analyses = session.exec(
        select(func.count("*")).where(Job.status == JobStatus.DONE)
    ).one()
    analyses_count = int(analyses)
    cost_per_analysis = (
        total_cost_usd / analyses_count if analyses_count > 0 else 0.0
    )
    return {
        "running_jobs": int(running_jobs),
        "total_cost_usd": total_cost_usd,
        "cost_per_analysis_usd": cost_per_analysis,
    }


def chatbot_stats(session: Session) -> dict[str, Any]:
    row = session.exec(
        select(
            func.count("*"),
            func.coalesce(func.sum(CostEvent.input_tokens), 0),
            func.coalesce(func.sum(CostEvent.output_tokens), 0),
            func.coalesce(func.sum(CostEvent.cost_usd), 0.0),
        ).where(CostEvent.stage == "chatbot")
    ).one()
    return {
        "messages": int(row[0]),
        "total_input_tokens": int(row[1]),
        "total_output_tokens": int(row[2]),
        "total_cost_usd": float(row[3]),
    }


def recent_errors(
    session: Session,
    window_seconds: int = 300,
    *,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    current = now if now is not None else datetime.now(UTC)
    threshold = current - timedelta(seconds=window_seconds)
    rows = session.exec(
        select(
            Job.last_error_type,
            func.count("*"),
            func.max(Job.completed_at),
        )
        .where(Job.status.in_([JobStatus.FAILED, JobStatus.CANCELLED]))  # type: ignore[attr-defined]
        .where(Job.completed_at.is_not(None))  # type: ignore[union-attr]
        .where(Job.completed_at >= threshold)  # type: ignore[operator]
        .where(Job.last_error_type.is_not(None))  # type: ignore[union-attr]
        .group_by(Job.last_error_type)
    ).all()

    items: list[dict[str, Any]] = []
    for error_type, count, last_at in rows:
        items.append(
            {
                "error_type": str(error_type),
                "count": int(count),
                "last_at": last_at,
            }
        )
    items.sort(key=lambda it: it["last_at"], reverse=True)
    items.sort(key=lambda it: int(it["count"]), reverse=True)
    return items
