from __future__ import annotations

from sqlalchemy import delete
from sqlmodel import Session, select

from app.models import CacheEntry, Report


def lookup_cache(session: Session, *, sha: str) -> Report | None:
    entry = session.exec(
        select(CacheEntry).where(CacheEntry.sha256 == sha)
    ).first()
    if entry is None:
        return None
    return session.get(Report, entry.report_id)


def insert_cache_entry(session: Session, *, sha: str, report_id: str) -> None:
    session.add(CacheEntry(sha256=sha, report_id=report_id, hit_count=0))


def increment_hit_count(session: Session, *, sha: str) -> None:
    entry = session.get(CacheEntry, sha)
    if entry is None:
        return
    entry.hit_count += 1
    session.add(entry)


def clear_all(session: Session) -> int:
    result = session.exec(delete(CacheEntry))
    return int(result.rowcount or 0)
