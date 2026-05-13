from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

from sqlalchemy import CursorResult, text
from sqlmodel import Session

from app.models.report import Report
from app.services.opt_in_store import OptInStore, PendingOptIn

if TYPE_CHECKING:
    from fastapi import FastAPI

logger = logging.getLogger(__name__)

_SWEEPER_INTERVAL_S = 60.0


def _commit_opt_in_true(session: Session, entry: PendingOptIn) -> str | None:
    new_report_id = entry.clean_report.id
    clean_json = entry.clean_report.model_dump_json()
    result = cast(
        CursorResult[object],
        session.execute(
            text(
                "UPDATE jobs SET opt_in=1, report_id=:rid, cache_key=:ck "
                "WHERE id=:jid AND opt_in IS NULL"
            ),
            {"rid": new_report_id, "ck": entry.cache_key, "jid": entry.job_id},
        ),
    )
    if result.rowcount == 0:
        session.rollback()
        logger.info("opt_in race lost to sweeper", extra={"job_id": entry.job_id})
        return None
    session.add(Report(id=new_report_id, clean_report=clean_json, sha256=entry.cache_key))
    session.flush()
    session.execute(
        text(
            "INSERT OR IGNORE INTO cache_entries "
            "(sha256, report_id, hit_count, created_at) "
            "VALUES (:sha, :rid, 0, CURRENT_TIMESTAMP)"
        ),
        {"sha": entry.cache_key, "rid": new_report_id},
    )
    session.commit()
    return new_report_id


def _commit_opt_in_false(session: Session, job_id: str) -> int:
    result = cast(
        CursorResult[object],
        session.execute(
            text("UPDATE jobs SET opt_in=0 WHERE id=:jid AND opt_in IS NULL"),
            {"jid": job_id},
        ),
    )
    session.commit()
    return result.rowcount


async def _opt_in_sweeper(app: FastAPI) -> None:
    while True:
        try:
            await asyncio.sleep(_SWEEPER_INTERVAL_S)
        except asyncio.CancelledError:
            return
        try:
            await _sweep_once(app)
        except Exception:
            logger.exception("opt_in sweeper iteration failed")


async def _sweep_once(app: FastAPI) -> None:
    store: OptInStore = app.state.opt_in_store
    session_factory = app.state.session_factory
    now = datetime.now(UTC)
    expired = await store.expired_ids(now)
    for jid in expired:
        entry = await store.pop(jid)
        if entry is None:
            continue
        with session_factory() as session:
            _commit_opt_in_false(session, jid)
        logger.info("opt-in timeout expired", extra={"job_id": jid})
