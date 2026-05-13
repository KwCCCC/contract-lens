from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest
from sqlalchemy import text
from sqlmodel import Session, SQLModel, create_engine

from app.api.schemas.report import ReportResponse, RiskSummary
from app.models.cache_entry import CacheEntry
from app.models.job import Job, JobStage, JobStatus
from app.models.report import Report
from app.services.opt_in_handler import (
    _commit_opt_in_false,
    _commit_opt_in_true,
    _sweep_once,
)
from app.services.opt_in_store import OptInStore, PendingOptIn


@pytest.fixture
def session_factory(tmp_path: Path) -> Callable[[], Session]:
    engine = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(engine)

    def _factory() -> Session:
        return Session(engine)

    return _factory


def _insert_done_job(
    factory: Callable[[], Session], *, sha: str = "a" * 64, opt_in: bool | None = None
) -> str:
    with factory() as session:
        job = Job(
            sha256=sha,
            status=JobStatus.DONE,
            current_stage=JobStage.DONE,
            opt_in=opt_in,
            completed_at=datetime.now(UTC),
        )
        session.add(job)
        session.commit()
        session.refresh(job)
        return job.id


def _make_report(report_id: str = "rep-x") -> ReportResponse:
    return ReportResponse(
        id=report_id,
        created_at=datetime.now(UTC),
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


def _make_entry(
    job_id: str,
    *,
    cache_key: str = "a" * 64,
    report_id: str = "rep-x",
    expires_in: timedelta = timedelta(minutes=30),
) -> PendingOptIn:
    return PendingOptIn(
        job_id=job_id,
        cache_key=cache_key,
        clean_report=_make_report(report_id),
        parties={"<HOST_0>": "홍길동"},
        expires_at=datetime.now(UTC) + expires_in,
    )


def _reload_job(factory: Callable[[], Session], job_id: str) -> Job:
    with factory() as session:
        job = session.get(Job, job_id)
        assert job is not None
        return job


def test_commit_opt_in_true_persists_three_rows(
    session_factory: Callable[[], Session],
) -> None:
    sha = "b" * 64
    jid = _insert_done_job(session_factory, sha=sha, opt_in=None)
    entry = _make_entry(jid, cache_key=sha, report_id="rep-1")
    with session_factory() as session:
        _commit_opt_in_true(session, entry)

    job = _reload_job(session_factory, jid)
    assert job.opt_in is True
    assert job.report_id == "rep-1"
    assert job.cache_key == sha

    with session_factory() as session:
        report = session.get(Report, "rep-1")
        assert report is not None
        assert "rep-1" in report.clean_report
        cache = session.get(CacheEntry, sha)
        assert cache is not None
        assert cache.report_id == "rep-1"


def test_commit_opt_in_true_idempotent_when_already_decided(
    session_factory: Callable[[], Session],
) -> None:
    sha = "c" * 64
    jid = _insert_done_job(session_factory, sha=sha, opt_in=False)
    entry = _make_entry(jid, cache_key=sha, report_id="rep-2")
    with session_factory() as session:
        _commit_opt_in_true(session, entry)

    job = _reload_job(session_factory, jid)
    assert job.opt_in is False
    assert job.report_id is None

    with session_factory() as session:
        assert session.get(Report, "rep-2") is None


def test_commit_opt_in_false_sets_zero_returns_one(
    session_factory: Callable[[], Session],
) -> None:
    jid = _insert_done_job(session_factory, opt_in=None)
    with session_factory() as session:
        rc = _commit_opt_in_false(session, jid)
    assert rc == 1
    job = _reload_job(session_factory, jid)
    assert job.opt_in is False


def test_commit_opt_in_false_idempotent_when_already_true(
    session_factory: Callable[[], Session],
) -> None:
    jid = _insert_done_job(session_factory, opt_in=True)
    with session_factory() as session:
        rc = _commit_opt_in_false(session, jid)
    assert rc == 0
    job = _reload_job(session_factory, jid)
    assert job.opt_in is True


def test_commit_opt_in_true_cache_entries_insert_or_ignore(
    session_factory: Callable[[], Session],
) -> None:
    sha = "d" * 64
    with session_factory() as session:
        session.add(Report(id="rep-prev", clean_report='{"prev":1}', sha256=sha))
        session.commit()
        session.add(CacheEntry(sha256=sha, report_id="rep-prev", hit_count=5))
        session.commit()

    jid = _insert_done_job(session_factory, sha=sha, opt_in=None)
    entry = _make_entry(jid, cache_key=sha, report_id="rep-new")
    with session_factory() as session:
        _commit_opt_in_true(session, entry)

    with session_factory() as session:
        cache = session.get(CacheEntry, sha)
        assert cache is not None
        assert cache.report_id == "rep-prev"
        assert cache.hit_count == 5
        count = session.execute(
            text("SELECT COUNT(*) FROM cache_entries WHERE sha256=:sha"),
            {"sha": sha},
        ).scalar_one()
        assert count == 1


async def test_sweep_once_marks_expired_false_and_pops(
    session_factory: Callable[[], Session],
) -> None:
    jid_expired = _insert_done_job(session_factory, sha="e" * 64, opt_in=None)
    jid_fresh = _insert_done_job(session_factory, sha="f" * 64, opt_in=None)

    store = OptInStore()
    await store.put(_make_entry(jid_expired, expires_in=timedelta(seconds=-10)))
    await store.put(_make_entry(jid_fresh, expires_in=timedelta(minutes=30)))

    app = cast(
        "object",
        SimpleNamespace(state=SimpleNamespace(opt_in_store=store, session_factory=session_factory)),
    )
    await _sweep_once(app)  # type: ignore[arg-type]

    assert await store.get(jid_expired) is None
    assert await store.get(jid_fresh) is not None

    expired_job = _reload_job(session_factory, jid_expired)
    assert expired_job.opt_in is False
    fresh_job = _reload_job(session_factory, jid_fresh)
    assert fresh_job.opt_in is None


async def test_sweep_once_skips_already_popped(
    session_factory: Callable[[], Session],
) -> None:
    jid = _insert_done_job(session_factory, opt_in=None)
    store = OptInStore()
    app = SimpleNamespace(state=SimpleNamespace(opt_in_store=store, session_factory=session_factory))
    await _sweep_once(app)  # type: ignore[arg-type]
    job = _reload_job(session_factory, jid)
    assert job.opt_in is None


async def test_opt_in_sweeper_cancellation_clean_exit(
    session_factory: Callable[[], Session],
) -> None:
    from app.services.opt_in_handler import _opt_in_sweeper

    store = OptInStore()
    app = SimpleNamespace(state=SimpleNamespace(opt_in_store=store, session_factory=session_factory))
    task = asyncio.create_task(_opt_in_sweeper(app))  # type: ignore[arg-type]
    await asyncio.sleep(0.01)
    task.cancel()
    await task
    assert task.done()
