---
name: T2-22-jobs-schema-patch
layer: 2
spec_refs: [spec-3 §3.1, spec-8 §2.5, spec-8 §7.4]
depends_on: [T0-06-sqlmodel-base]
status: todo
---

# T2-22 — jobs 모델에 4 컬럼 추가 (report_id / cache_key / last_event_seq / started_at)

**Goal:** T2-05 (stage-machine) / T2-16 (optin-persist) unblock. D-35 결정에 따라 jobs 모델에 신규 컬럼 4개만 추가. 의미 동일 기존 컬럼 (`last_error_type/detail`) rename 금지.

## Files

- Modify: `backend/src/app/models/job.py` — 4 컬럼 추가
- Create: `backend/alembic/versions/0002_jobs_schema_patch.py` — upgrade/downgrade
- Modify: `backend/tests/test_models.py` — 신규 컬럼 검증 추가

## Acceptance test

```python
# tests/test_models.py 추가분
from datetime import datetime, UTC
from app.models import Job

def test_job_has_new_columns_with_defaults():
    j = Job(sha256="abc")
    assert j.report_id is None
    assert j.cache_key is None
    assert j.last_event_seq == 0
    assert j.started_at is None

def test_job_accepts_new_column_values():
    now = datetime.now(UTC)
    j = Job(sha256="abc", report_id="rep-1", cache_key="ck-1", last_event_seq=7, started_at=now)
    assert j.report_id == "rep-1"
    assert j.cache_key == "ck-1"
    assert j.last_event_seq == 7
    assert j.started_at == now

def test_job_existing_error_columns_preserved():
    j = Job(sha256="abc", last_error_type="upstage_unavailable", last_error_detail="503")
    assert j.last_error_type == "upstage_unavailable"
    assert j.last_error_detail == "503"
```

```python
# 신규 tests/test_alembic_migration.py
from sqlalchemy import create_engine, text
from alembic.config import Config
from alembic import command
from pathlib import Path

def test_0002_upgrade_adds_jobs_columns(tmp_path):
    db = tmp_path / "t.db"
    cfg = Config(str(Path(__file__).parent.parent / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db}")
    command.upgrade(cfg, "head")
    eng = create_engine(f"sqlite:///{db}")
    with eng.connect() as c:
        cols = {r[1] for r in c.exec_driver_sql("PRAGMA table_info(jobs)").fetchall()}
    for name in ("report_id", "cache_key", "last_event_seq", "started_at"):
        assert name in cols
    for name in ("last_error_type", "last_error_detail", "current_stage_started_at"):
        assert name in cols, f"기존 컬럼 {name} 보존 실패"

def test_0002_downgrade_drops_only_new_columns(tmp_path):
    db = tmp_path / "t.db"
    cfg = Config(str(Path(__file__).parent.parent / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db}")
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0001")
    eng = create_engine(f"sqlite:///{db}")
    with eng.connect() as c:
        cols = {r[1] for r in c.exec_driver_sql("PRAGMA table_info(jobs)").fetchall()}
    for name in ("report_id", "cache_key", "last_event_seq", "started_at"):
        assert name not in cols
    for name in ("last_error_type", "last_error_detail"):
        assert name in cols
```

## DoD

- [ ] G-1: 위 5 test + 기존 test_models.py 전체 통과
- [ ] G-2: Alembic upgrade/downgrade roundtrip 정상 (sqlite 기준)
- [ ] G-3: mypy strict + ruff clean. 신규 컬럼 type annotation = spec 정합 (`int` for last_event_seq non-null + server default 0)
- [ ] G-4: D-35 채택 검증 — `last_error_type/detail` 컬럼 명 그대로 보존 + 4 신규 컬럼만 추가

## Implementation pointer

- `Job` model: `report_id: str | None = Field(default=None, index=True)`, `cache_key: str | None = Field(default=None, index=True)`, `last_event_seq: int = Field(default=0, nullable=False)`, `started_at: datetime | None = Field(default=None)`
- Alembic migration: `op.batch_alter_table('jobs')` 안에서 `add_column` 4회 + index 2개 (report_id, cache_key). downgrade 는 drop_column 4회
- D-35 의 의미 동일 alias: 본 task 는 컬럼만 추가. spec helper 의 `error_code/message` 인자 → `last_error_type/detail` 매핑은 호출 site (T2-05, T2-16) 의 책임
- spec-3 §3.1 갱신은 본 task 범위 외 (별도 spec 본문 갱신 — Tier 3 격상 후보, 마감 후 처리)
