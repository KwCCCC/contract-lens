---
name: T0-07-alembic-init
layer: 0
spec_refs: [spec-3 §4, spec-3 §3.7, spec-3 §5]
depends_on: [T0-06-sqlmodel-base]
status: todo
---

# T0-07 — Alembic 0001 initial schema

**Goal:** Alembic 환경 + 0001 migration — 9 테이블 + 인덱스 + PRAGMA 적용. `scripts/init-db.sh` 가 fresh DB 를 한 번에 build.

## Files

- Create: `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/script.py.mako`, `backend/alembic/versions/0001_initial_schema.py`, `scripts/init-db.sh`
- Modify: `backend/src/app/db.py` (lifespan 에 PRAGMA 적용 추가, T0-06 와 합쳐도 OK)

## Acceptance test

```bash
rm -f data/contract.db
bash scripts/init-db.sh
sqlite3 data/contract.db ".tables" | tr -s ' ' '\n' | sort
# 9 테이블 출력
sqlite3 data/contract.db "PRAGMA journal_mode;"  # → wal
sqlite3 data/contract.db "PRAGMA foreign_keys;"  # → 1
sqlite3 data/contract.db ".indices jobs" | grep -q idx_jobs_status_optin
sqlite3 data/contract.db ".indices cost_events" | grep -q idx_cost_events_created_api
cd backend && uv run alembic check  # autogenerate diff empty
```

## DoD

- [ ] G-1: 위 명령 모두 통과
- [ ] G-2: `tests/test_migrations.py` (downgrade head→base → upgrade head 왕복 성공) 통과
- [ ] G-3: ruff/mypy clean (alembic/env.py 도 strict)
- [ ] G-4: spec-3 §4 인덱스 표 (`idx_jobs_status_optin` / `idx_precedents_dim` / `idx_stats_dim_year` / `idx_cost_events_created_api` / `idx_cost_events_created_stage` 등) 모두 0001 에 존재

## Implementation pointer

- spec-3 §3.7 PRAGMA: `journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000`
- spec-3 §4 인덱스 표 — 0001 의 `op.create_index(...)` 일괄 적용
- alembic `script_location = backend/alembic`, sqlalchemy.url 은 env.py 에서 `os.environ['DATABASE_URL']` 또는 fallback
- `scripts/init-db.sh`: `cd backend && uv run alembic upgrade head` + (옵션) Chroma init 호출 (T0-08 에서 합침)
- `alembic check` (1.10+) 로 SQLModel ↔ migration drift 검증 CI 게이트
