---
name: T0-06-sqlmodel-base
layer: 0
spec_refs: [spec-3 §1, spec-3 §3, spec-6 §3, spec-10 §7, spec-13 trigger, spec-14 D-2]
depends_on: [T0-02-backend-pyproject]
status: todo
---

# T0-06 — SQLModel 9 클래스 + engine

**Goal:** 9 테이블 SQLModel — `jobs / reports / cache_entries / cost_events / aggregated_stats / samples / standard_clauses / precedents / stats` + `db.py` (engine pool_size=1, max_overflow=0, PRAGMA WAL + foreign_keys + busy_timeout).

## Files

- Create: `backend/src/app/db.py`, `backend/src/app/models/__init__.py`, `backend/src/app/models/{job,report,cache_entry,cost_event,aggregated_stat,sample,standard_clause,precedent,stat}.py`, `backend/tests/test_models.py`

## Acceptance test

```python
# tests/test_models.py
from sqlmodel import SQLModel, create_engine, Session
from app.models import (Job, Report, CacheEntry, CostEvent, AggregatedStat,
                        Sample, StandardClause, Precedent, Stat)

def test_create_all_tables(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path}/t.db')
    SQLModel.metadata.create_all(engine)
    with engine.connect() as c:
        names = {r[0] for r in c.exec_driver_sql(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
    expected = {'jobs','reports','cache_entries','cost_events','aggregated_stats',
                'samples','standard_clauses','precedents','stats'}
    assert expected.issubset(names)

def test_jobs_has_required_columns(tmp_path):
    # spec-3 §3.1 + spec-10 §6.3 + spec-14
    engine = create_engine(f'sqlite:///{tmp_path}/t.db')
    SQLModel.metadata.create_all(engine)
    with engine.connect() as c:
        cols = {r[1] for r in c.exec_driver_sql("PRAGMA table_info(jobs)")}
    for col in ('id','sha256','status','current_stage','current_stage_started_at',
                'opt_in','consent_acknowledged_at','last_error_type','last_error_detail',
                'completed_at','created_at','source_kind'):
        assert col in cols, f"jobs missing {col}"

def test_samples_has_risk_summary(tmp_path):
    # spec-13 trigger
    engine = create_engine(f'sqlite:///{tmp_path}/t.db')
    SQLModel.metadata.create_all(engine)
    with engine.connect() as c:
        cols = {r[1] for r in c.exec_driver_sql("PRAGMA table_info(samples)")}
    assert 'risk_summary' in cols
    assert 'description' in cols
    assert 'prebaked_report_id' in cols
```

## DoD

- [ ] G-1: 위 3 test 통과
- [ ] G-2: 각 모델의 round-trip insert/select 단위 test 통과
- [ ] G-3: mypy strict + ruff clean (`SQLModel` `Field(..., index=True)` 사용)
- [ ] G-4: spec-3 §3 컬럼 표 ↔ SQLModel 1:1, spec-6 §3 standard_clauses/precedents/stats 컬럼 1:1

## Implementation pointer

- spec-3 §3.1 jobs: id (uuid str PK), sha256 (str FK→cache_entries.sha256 NULL), status (Literal['queued','running','done','failed','cancelled']), current_stage (Literal STAGE_KEYS), current_stage_started_at, opt_in (bool NULL), consent_acknowledged_at (datetime NOT NULL), last_error_type/detail, completed_at, created_at, source_kind
- spec-3 §3.2 samples: id (PK), title, industry, description (TEXT NOT NULL), prebaked_report_id (FK→reports.id NULL), risk_summary (TEXT NOT NULL, spec-13 trigger)
- spec-3 §3.3 reports: id (PK), sha256 (FK NULL), clean_report (JSON NOT NULL), created_at
- spec-3 §3.4 cache_entries: sha256 (PK), report_id (FK→reports.id NOT NULL), hit_count (default 0), created_at
- spec-3 §3.5 aggregated_stats: id, dimension_key (Literal 10), industry, year, sample_count, distribution (JSON), created_at
- spec-3 §3.6 cost_events: id, job_id (FK NULL — admin source), stage, mode, api, model, input_tokens, output_tokens, cost_usd (DECIMAL), latency_ms, created_at
- spec-6 §3 standard_clauses: id (PK), base_id, contract_type, dimension_keys (JSON list), title, text, source (URL), created_at
- spec-6 §3 precedents: id (PK), dimension_key (Literal 10), court, decided_at, case_no, summary, source (URL .go.kr/.or.kr suffix), created_at
- spec-6 §3 stats: id (PK), dimension_key (Literal), industry, year, value (JSON), source (URL), created_at
- `db.py`: `create_engine(..., connect_args={'check_same_thread': False}, pool_size=1, max_overflow=0)`, lifespan event → `PRAGMA journal_mode=WAL`, `PRAGMA foreign_keys=ON`, `PRAGMA busy_timeout=5000`
