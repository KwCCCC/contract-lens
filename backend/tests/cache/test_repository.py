from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.cache.repository import (
    increment_hit_count,
    insert_cache_entry,
    lookup_cache,
)
from app.models import CacheEntry, Report


@pytest.fixture
def session(tmp_path: object) -> Iterator[Session]:
    engine = create_engine(f"sqlite:///{tmp_path}/t.db")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def test_lookup_miss_returns_none(session: Session) -> None:
    assert lookup_cache(session, sha="0" * 64) is None


def test_insert_then_lookup_hit(session: Session) -> None:
    report = Report(clean_report='{"paragraphs": []}')
    session.add(report)
    session.commit()
    session.refresh(report)
    insert_cache_entry(session, sha="a" * 64, report_id=report.id)
    session.commit()
    hit = lookup_cache(session, sha="a" * 64)
    assert hit is not None
    assert hit.id == report.id


def test_hit_count_increments(session: Session) -> None:
    report = Report(clean_report="{}")
    session.add(report)
    session.commit()
    session.refresh(report)
    insert_cache_entry(session, sha="b" * 64, report_id=report.id)
    session.commit()
    increment_hit_count(session, sha="b" * 64)
    session.commit()
    increment_hit_count(session, sha="b" * 64)
    session.commit()
    entry = session.get(CacheEntry, "b" * 64)
    assert entry is not None
    assert entry.hit_count == 2


def test_lost_update_tolerated(session: Session) -> None:
    report = Report(clean_report="{}")
    session.add(report)
    session.commit()
    session.refresh(report)
    insert_cache_entry(session, sha="c" * 64, report_id=report.id)
    session.commit()
    for _ in range(5):
        increment_hit_count(session, sha="c" * 64)
    session.commit()
    entry = session.get(CacheEntry, "c" * 64)
    assert entry is not None
    assert entry.hit_count >= 1
