from __future__ import annotations

from sqlalchemy import func
from sqlmodel import Session, select

from app.models.cost_event import CostEvent

CANONICAL_APIS: tuple[str, ...] = (
    "document_parse",
    "information_extraction",
    "solar_pro_3",
    "document_classification",
)

_SHORT_TO_CANONICAL: dict[str, str] = {
    "parse": "document_parse",
    "extract": "information_extraction",
    "chat": "solar_pro_3",
    "embed": "solar_pro_3",
    "classify": "document_classification",
}


def distribution(session: Session) -> list[dict[str, float | str]]:
    rows = session.exec(
        select(CostEvent.api, func.coalesce(func.sum(CostEvent.cost_usd), 0.0)).group_by(
            CostEvent.api
        )
    ).all()

    totals: dict[str, float] = {api: 0.0 for api in CANONICAL_APIS}
    for raw_api, raw_sum in rows:
        canonical = _SHORT_TO_CANONICAL.get(raw_api) or (
            raw_api if raw_api in CANONICAL_APIS else None
        )
        if canonical is None:
            continue
        totals[canonical] += float(raw_sum)

    items: list[dict[str, float | str]] = [
        {"api": api, "cost_usd": totals[api]} for api in CANONICAL_APIS
    ]
    items.sort(key=lambda it: float(it["cost_usd"]), reverse=True)
    return items
