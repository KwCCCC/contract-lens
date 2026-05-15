from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

import app.models  # noqa: F401
from app.cache.repository import (
    delete_by_sha,
    list_recent,
)
from app.models import CacheEntry, Report


def _make_session(tmp_path: Path) -> Session:
    engine = create_engine(
        f"sqlite:///{tmp_path}/t.db", connect_args={"check_same_thread": False}
    )
    SQLModel.metadata.create_all(engine)
    return Session(engine)


def _seed(session: Session, n: int) -> list[str]:
    shas: list[str] = []
    base = datetime(2026, 5, 15, tzinfo=UTC)
    for i in range(n):
        report = Report(clean_report="{}")
        session.add(report)
        session.commit()
        session.refresh(report)
        sha = f"{i:064x}"
        entry = CacheEntry(
            sha256=sha,
            report_id=report.id,
            hit_count=i,
            created_at=base + timedelta(minutes=i),
        )
        session.add(entry)
        shas.append(sha)
    session.commit()
    return shas


def test_list_recent_empty(tmp_path: Path) -> None:
    with _make_session(tmp_path) as session:
        items, total = list_recent(session, limit=100)
    assert items == []
    assert total == 0


def test_list_recent_returns_created_at_desc(tmp_path: Path) -> None:
    with _make_session(tmp_path) as session:
        shas = _seed(session, 3)
        items, total = list_recent(session, limit=100)
    assert total == 3
    assert [e.sha256 for e in items] == list(reversed(shas))


def test_list_recent_limit_caps_items_but_not_total(tmp_path: Path) -> None:
    with _make_session(tmp_path) as session:
        _seed(session, 101)
        items, total = list_recent(session, limit=100)
    assert len(items) == 100
    assert total == 101


def test_delete_by_sha_existing(tmp_path: Path) -> None:
    with _make_session(tmp_path) as session:
        shas = _seed(session, 3)
        deleted = delete_by_sha(session, sha=shas[0])
        session.commit()
        items, total = list_recent(session, limit=100)
    assert deleted is True
    assert total == 2
    assert all(e.sha256 != shas[0] for e in items)


def test_delete_by_sha_missing(tmp_path: Path) -> None:
    with _make_session(tmp_path) as session:
        _seed(session, 2)
        deleted = delete_by_sha(session, sha="ff" * 32)
        session.commit()
        _, total = list_recent(session, limit=100)
    assert deleted is False
    assert total == 2
