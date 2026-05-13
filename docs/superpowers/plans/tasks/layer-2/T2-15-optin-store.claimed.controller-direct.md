---
name: T2-15-optin-store
layer: 2
spec_refs: [spec-8 D-5, spec-10 Q1]
depends_on: [T2-03-task-manager]
status: todo
---

# T2-15 — OptInStore (in-memory + sweeper + first-write-wins)

**Goal:** `optin/store.py` 에 `OptInStore` — `dict[job_id, PendingOptIn]` + 60s sweeper coroutine + first-write-wins idempotency + `PendingOptIn.parties: list[str]` 별개 필드 (ReportResponse 안에 두지 않음 — PII leak 방어).

## Files

- Create: `backend/src/app/optin/__init__.py`, `backend/src/app/optin/store.py`
- Create: `backend/tests/optin/__init__.py`, `backend/tests/optin/test_store.py`

## Acceptance test

```python
# tests/optin/test_store.py
import asyncio
import pytest
from datetime import timedelta
from app.optin.store import OptInStore, PendingOptIn

@pytest.mark.asyncio
async def test_register_and_get():
    s = OptInStore(ttl=timedelta(minutes=30))
    s.register("j-1", _entry(parties=["홍길동"]))
    e = s.get("j-1")
    assert e.parties == ["홍길동"]

@pytest.mark.asyncio
async def test_first_write_wins_idempotency():
    s = OptInStore(ttl=timedelta(minutes=30))
    s.register("j-1", _entry(parties=["A"]))
    s.register("j-1", _entry(parties=["B"]))  # 무시
    assert s.get("j-1").parties == ["A"]

@pytest.mark.asyncio
async def test_pop_removes():
    s = OptInStore(ttl=timedelta(minutes=30))
    s.register("j-1", _entry(parties=["A"]))
    popped = s.pop("j-1")
    assert popped is not None
    assert s.get("j-1") is None

@pytest.mark.asyncio
async def test_sweeper_evicts_expired(monkeypatch):
    s = OptInStore(ttl=timedelta(seconds=0.1))
    s.register("j-1", _entry(parties=["A"]))
    await asyncio.sleep(0.15)
    s.sweep()
    assert s.get("j-1") is None

@pytest.mark.asyncio
async def test_sweeper_keeps_fresh():
    s = OptInStore(ttl=timedelta(minutes=30))
    s.register("j-1", _entry(parties=["A"]))
    s.sweep()
    assert s.get("j-1") is not None

@pytest.mark.asyncio
async def test_parties_is_separate_field_from_report():
    # PII leak 방어: parties 가 ReportResponse 와 분리
    e = _entry(parties=["홍길동"], clean_report='{"contract_type":"x"}')
    assert "홍길동" not in e.clean_report

@pytest.mark.asyncio
async def test_periodic_sweeper_task():
    s = OptInStore(ttl=timedelta(seconds=0.1), sweep_interval=0.05)
    s.register("j-1", _entry(parties=["A"]))
    t = asyncio.create_task(s.run_sweeper())
    await asyncio.sleep(0.2)
    t.cancel()
    try:
        await t
    except asyncio.CancelledError:
        pass
    assert s.get("j-1") is None
```

## DoD

- [ ] G-1: 7 test 통과
- [ ] G-2: sweeper coroutine cancel 안전
- [ ] G-3: mypy strict + ruff clean. `PendingOptIn = dataclass(frozen=True) { clean_report: str, parties: list[str], created_at: datetime }`
- [ ] G-4: spec-10 Q1: `parties` 는 `PendingOptIn` 의 별개 필드 (ReportResponse 안에 없음) — 단위 테스트로 확인

## Implementation pointer

- spec-8 D-5: in-memory store + first-write-wins (동일 job_id 재호출 = idempotent)
- spec-10 Q1: PII leak 방어 — parties 를 ReportResponse 안에 두지 않음
- TTL = 30분 (opt_in 결정 timeout), sweep_interval = 60s
- `run_sweeper`: `while True: await asyncio.sleep(self.sweep_interval); self.sweep()` — CancelledError 빠져나옴
- 영속성 없음 — 프로세스 재시작 시 모든 PendingOptIn 손실 (= reports row 도 영속 0). 의도된 trade-off.
