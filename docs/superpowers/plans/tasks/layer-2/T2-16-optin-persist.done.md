---
name: T2-16-optin-persist
layer: 2
spec_refs: [spec-8 §7.3, spec-4 D-3]
depends_on: [T2-15-optin-store, T1-15-cache-repo, T2-22-jobs-schema-patch]
status: todo
---

# T2-16 — opt_in 트랜잭션 (jobs UPDATE → reports INSERT → cache_entries INSERT OR IGNORE)

**Goal:** `optin/handler.py` 에 `async handle_opt_in(job_id, opt_in: bool, session, store) -> OptInResult` — opt_in=true: 3-statement 단일 트랜잭션 (jobs UPDATE 먼저 → reports INSERT → cache_entries INSERT OR IGNORE), opt_in=false: store.pop 만, 둘 다 idempotent.

## Files

- Create: `backend/src/app/optin/handler.py`
- Create: `backend/tests/optin/test_handler.py`

## Acceptance test

```python
# tests/optin/test_handler.py
import pytest
from app.optin.handler import handle_opt_in
from app.optin.store import OptInStore, PendingOptIn

@pytest.mark.asyncio
async def test_opt_in_true_inserts_reports_and_cache(session, store, done_job):
    store.register(done_job.id, _entry(parties=["홍길동"], clean_report='{"x":1}'))
    result = await handle_opt_in(done_job.id, True, session, store)
    assert result.persisted is True
    # reports row 존재
    row = session.exec("SELECT * FROM reports WHERE job_id=?", (done_job.id,)).first()
    assert row is not None
    # cache_entries 존재
    cache = session.exec("SELECT * FROM cache_entries WHERE sha256=?", (done_job.sha256,)).first()
    assert cache is not None
    # OptInStore 제거
    assert store.get(done_job.id) is None
    # jobs.opt_in_status = 'persisted'
    j = _get_job(session, done_job.id)
    assert j.opt_in_status == "persisted"

@pytest.mark.asyncio
async def test_opt_in_false_no_persist(session, store, done_job):
    store.register(done_job.id, _entry(parties=["A"]))
    result = await handle_opt_in(done_job.id, False, session, store)
    assert result.persisted is False
    assert session.exec("SELECT COUNT(*) FROM reports WHERE job_id=?", (done_job.id,)).first()[0] == 0
    assert store.get(done_job.id) is None
    j = _get_job(session, done_job.id)
    assert j.opt_in_status == "declined"

@pytest.mark.asyncio
async def test_opt_in_race_first_write_wins(session, store, done_job):
    import asyncio
    store.register(done_job.id, _entry(parties=["A"]))
    t1 = asyncio.create_task(handle_opt_in(done_job.id, True, session, store))
    t2 = asyncio.create_task(handle_opt_in(done_job.id, False, session, store))
    r1, r2 = await asyncio.gather(t1, t2, return_exceptions=True)
    # 결과 = 하나만 persisted, 다른 하나는 idempotent (no-op)
    persisted_count = session.exec("SELECT COUNT(*) FROM reports WHERE job_id=?", (done_job.id,)).first()[0]
    assert persisted_count in (0, 1)

@pytest.mark.asyncio
async def test_opt_in_transaction_atomic_rollback(session, store, done_job, monkeypatch):
    store.register(done_job.id, _entry(parties=["A"]))
    # reports INSERT 도중 강제 실패 → 트랜잭션 전체 롤백
    def _boom(*a, **kw):
        raise RuntimeError("disk full")
    monkeypatch.setattr("app.db.repos.reports.insert_report", _boom)
    with pytest.raises(RuntimeError):
        await handle_opt_in(done_job.id, True, session, store)
    # jobs.opt_in_status 변경 안 됨 (롤백)
    j = _get_job(session, done_job.id)
    assert j.opt_in_status != "persisted"

@pytest.mark.asyncio
async def test_cache_entries_insert_or_ignore_on_duplicate(session, store, done_job):
    # 동일 sha 의 cache 이미 존재
    _seed_cache(session, done_job.sha256, report_blob='{"prev":1}')
    store.register(done_job.id, _entry(parties=["A"], clean_report='{"new":1}'))
    await handle_opt_in(done_job.id, True, session, store)
    # cache row 1개 (이전 것 유지)
    cnt = session.exec("SELECT COUNT(*) FROM cache_entries WHERE sha256=?", (done_job.sha256,)).first()[0]
    assert cnt == 1
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: 트랜잭션 원자성 (rollback test 통과)
- [ ] G-3: mypy strict + ruff clean. `OptInResult = dataclass { persisted: bool }`
- [ ] G-4: spec-8 §7.3 의 3-statement 순서 (jobs UPDATE → reports INSERT → cache_entries INSERT OR IGNORE) 정합

## Implementation pointer

- spec-8 §7.3: 3-statement 단일 트랜잭션 — `with session.begin():` 블록 안에 묶음
- spec-4 D-3: `cache_entries.sha256` UNIQUE 제약 → `INSERT OR IGNORE` 로 중복 무시 (race 안전)
- opt_in=false 도 idempotent: `store.pop` + `jobs.opt_in_status = 'declined'` UPDATE
- store 에 entry 없음 = 이미 처리됨 → `OptInResult(persisted=False)` 반환 (404 아님, Layer 3 매핑)
- 트랜잭션 실패 시 store.pop 도 롤백되지 않음 — store 는 메모리라 별도 처리. handler 가 트랜잭션 commit 성공 후 store.pop.

## Block reason (worker=controller-direct, 2026-05-13T07:55Z)

spec-8 §7.4 `_commit_opt_in_true` 가 jobs.report_id / jobs.cache_key 컬럼에 UPDATE 의존. 현재 Job 모델 (`backend/src/app/models/job.py`) 에 두 컬럼 누락. 이는 D-30 (T2-05) 의 jobs schema drift 와 동일 root cause:

- spec-3 §3.1 jobs SSOT: id / sha256 / status / current_stage / started_at / last_event_seq / completed_at / opt_in / report_id / cache_key / error_code / error_message
- 실제 Job 모델: id / sha256 / status / current_stage / current_stage_started_at / opt_in / consent_acknowledged_at / last_error_type / last_error_detail / completed_at / created_at / source_kind

누락: `report_id`, `cache_key`, `last_event_seq`, `started_at`, `error_code`, `error_message`. 다른 컬럼 (`last_error_type`/`last_error_detail`/`current_stage_started_at`/`consent_acknowledged_at`/`source_kind`) 와 충돌.

본 task 범위 외 (D-30 권장 해소책 `chore-T0-06-jobs-schema-patch` 신설 후 재진입). Tier 3 block — 사용자 결정 대기.

추가: spec §7.3 의 POST /opt-in HTTP handler 자체는 L3 layer (router) 책임. 본 task 의 두 트랜잭션 helper (`_commit_opt_in_true`, `_commit_opt_in_false`) + sweeper module 함수 (`_opt_in_sweeper(app)`, D-33 에서 T2-16 으로 분리) 까지가 T2-16 범위 — 셋 다 jobs schema 결정에 의존.
