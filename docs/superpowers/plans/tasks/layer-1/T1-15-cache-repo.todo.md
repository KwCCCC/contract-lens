---
name: T1-15-cache-repo
layer: 1
spec_refs: [spec-4 §3.1, spec-4 §3.2]
depends_on: [T0-06-sqlmodel-base, T1-14-cache-sha]
status: todo
---

# T1-15 — cache_entries lookup + insert + hit_count UPDATE

**Goal:** `cache/repository.py` 의 `lookup_cache(sha) -> Report | None` + `insert_cache_entry(sha, report_id)` + `increment_hit_count(sha)` (lost update 허용).

## Files

- Create: `backend/src/app/cache/repository.py`, `backend/tests/cache/test_repository.py`

## Acceptance test

```python
# tests/cache/test_repository.py
import pytest
from sqlmodel import Session, SQLModel, create_engine
from app.models import CacheEntry, Report
from app.cache.repository import lookup_cache, insert_cache_entry, increment_hit_count

@pytest.fixture
def session(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path}/t.db')
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s

def test_lookup_miss_returns_none(session):
    assert lookup_cache(session, sha='0' * 64) is None

def test_insert_then_lookup_hit(session):
    report = Report(clean_report={'paragraphs': []})
    session.add(report); session.commit(); session.refresh(report)
    insert_cache_entry(session, sha='a' * 64, report_id=report.id)
    session.commit()
    hit = lookup_cache(session, sha='a' * 64)
    assert hit is not None
    assert hit.id == report.id

def test_hit_count_increments(session):
    report = Report(clean_report={})
    session.add(report); session.commit(); session.refresh(report)
    insert_cache_entry(session, sha='b' * 64, report_id=report.id)
    session.commit()
    increment_hit_count(session, sha='b' * 64); session.commit()
    increment_hit_count(session, sha='b' * 64); session.commit()
    entry = session.get(CacheEntry, 'b' * 64)
    assert entry.hit_count == 2

def test_lost_update_tolerated(session):
    # spec-4 §3.2: 동시 increment 시 lost update 허용 (race 조건 무방)
    report = Report(clean_report={})
    session.add(report); session.commit(); session.refresh(report)
    insert_cache_entry(session, sha='c' * 64, report_id=report.id)
    session.commit()
    # 정확성 검증 없이 race 가 raise 안 함만 확인
    for _ in range(5):
        increment_hit_count(session, sha='c' * 64)
    session.commit()
    entry = session.get(CacheEntry, 'c' * 64)
    assert entry.hit_count >= 1  # lost update 허용 — 정확한 값 검증 안 함
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: insert + lookup round-trip 단위 test 통과
- [ ] G-3: mypy strict + ruff clean. `Session` 명시적 주입 (의존성 역전)
- [ ] G-4: spec-4 §3.1 lookup-then-branch 패턴 = `lookup_cache → None 이면 pipeline 실행 → insert_cache_entry`, spec-4 §3.2 — increment 가 SELECT-then-UPDATE 단순 흐름 (FOR UPDATE 미사용)

## Implementation pointer

- spec-4 §3.1: cache_entries lookup → hit 시 즉시 Report 반환, miss 시 pipeline 실행 후 insert (Layer 2 호출자 책임)
- spec-4 §3.2: `increment_hit_count` 는 단순 `entry.hit_count += 1; session.add(entry)` — lost update 허용 (analytics 용도라 정확성 미보장)
- `lookup_cache(session: Session, *, sha: str) -> Report | None`: `session.exec(select(CacheEntry).where(CacheEntry.sha256 == sha))` → entry 가 있으면 `session.get(Report, entry.report_id)` 반환
- `insert_cache_entry(session: Session, *, sha: str, report_id: str) -> None`: `CacheEntry(sha256=sha, report_id=report_id, hit_count=0)` add. commit 은 호출자 책임
- `increment_hit_count(session: Session, *, sha: str) -> None`: entry 가 None 이면 silent return (lookup miss 후 호출 가능성)
