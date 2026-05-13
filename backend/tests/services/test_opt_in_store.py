from __future__ import annotations

from dataclasses import fields
from datetime import UTC, datetime, timedelta

import pytest

from app.api.schemas.report import ReportResponse, RiskSummary
from app.services.opt_in_store import OptInStore, PendingOptIn


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _empty_report(report_id: str = "rep-1") -> ReportResponse:
    return ReportResponse(
        id=report_id,
        created_at=_utcnow(),
        contract_type_label=None,
        risk_summary=RiskSummary(
            level="low",
            total_clauses=0,
            red_count=0,
            amber_count=0,
            green_count=0,
            score=100,
            lawyer_cta=False,
        ),
        clauses=[],
    )


def _entry(
    job_id: str = "j-1",
    *,
    parties: dict[str, str] | None = None,
    expires_in: timedelta = timedelta(minutes=30),
    cache_key: str = "ck-1",
    report_id: str = "rep-1",
) -> PendingOptIn:
    return PendingOptIn(
        job_id=job_id,
        cache_key=cache_key,
        clean_report=_empty_report(report_id),
        parties=parties or {"호스트": "홍길동"},
        expires_at=_utcnow() + expires_in,
    )


@pytest.mark.asyncio
async def test_put_then_get_returns_same_entry() -> None:
    store = OptInStore()
    entry = _entry()
    await store.put(entry)
    got = await store.get("j-1")
    assert got is entry


@pytest.mark.asyncio
async def test_get_missing_returns_none() -> None:
    store = OptInStore()
    assert await store.get("nope") is None


@pytest.mark.asyncio
async def test_last_write_wins_on_same_job_id() -> None:
    store = OptInStore()
    first = _entry(parties={"호스트": "A"})
    second = _entry(parties={"호스트": "B"})
    await store.put(first)
    await store.put(second)
    got = await store.get("j-1")
    assert got is second


@pytest.mark.asyncio
async def test_pop_removes_entry() -> None:
    store = OptInStore()
    entry = _entry()
    await store.put(entry)
    popped = await store.pop("j-1")
    assert popped is entry
    assert await store.get("j-1") is None


@pytest.mark.asyncio
async def test_pop_missing_returns_none() -> None:
    store = OptInStore()
    assert await store.pop("nope") is None


@pytest.mark.asyncio
async def test_expired_ids_returns_only_past_expires_at() -> None:
    store = OptInStore()
    now = _utcnow()
    fresh = _entry(job_id="fresh", expires_in=timedelta(minutes=30))
    stale = _entry(job_id="stale", expires_in=timedelta(seconds=-1))
    await store.put(fresh)
    await store.put(stale)
    expired = await store.expired_ids(now)
    assert expired == ["stale"]


@pytest.mark.asyncio
async def test_pending_opt_in_has_5_fields_including_parties_dict() -> None:
    field_names = {f.name for f in fields(PendingOptIn)}
    assert field_names == {"job_id", "cache_key", "clean_report", "parties", "expires_at"}
    entry = _entry(parties={"호스트": "홍길동", "게스트": "김철수"})
    assert entry.parties == {"호스트": "홍길동", "게스트": "김철수"}
    serialized = entry.clean_report.model_dump_json()
    assert "홍길동" not in serialized
    assert "김철수" not in serialized


def test_pending_opt_in_is_frozen() -> None:
    from dataclasses import FrozenInstanceError

    entry = _entry()
    with pytest.raises(FrozenInstanceError):
        entry.job_id = "mutated"  # type: ignore[misc]
