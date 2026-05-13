---
name: T2-18-pipeline-complete-optin
layer: 2
spec_refs: [spec-8 §7.1, spec-5 D-2]
depends_on: [T2-14-run-pipeline, T2-15-optin-store]
status: todo
---

# T2-18 — _complete_pipeline_pending_optin (done 시 OptInStore 등록)

**Goal:** `pipeline/runner.py` 의 `_complete_pipeline_pending_optin(job_id, analysis_result, store)` — pipeline done 직후 호출. OptInStore 에 `PendingOptIn(clean_report=json, parties=analysis_result.parties)` 등록. opt_in 결정 timeout 30분 (OptInStore TTL). 미결정 결과의 source-of-truth = OptInStore (영속 0).

## Files

- Modify: `backend/src/app/pipeline/runner.py` (helper 추가)
- Create: `backend/tests/pipeline/test_complete_optin.py`

## Acceptance test

```python
# tests/pipeline/test_complete_optin.py
import pytest
from app.pipeline.runner import _complete_pipeline_pending_optin

@pytest.mark.asyncio
async def test_complete_registers_in_store(store, done_job, analysis_result):
    _complete_pipeline_pending_optin(done_job.id, analysis_result, store)
    entry = store.get(done_job.id)
    assert entry is not None
    assert entry.parties == analysis_result.parties

@pytest.mark.asyncio
async def test_parties_stored_separately_from_report(store, done_job, analysis_result):
    # PII leak 방어 검증
    analysis_result.parties.append("홍길동")
    _complete_pipeline_pending_optin(done_job.id, analysis_result, store)
    entry = store.get(done_job.id)
    assert "홍길동" not in entry.clean_report
    assert "홍길동" in entry.parties

@pytest.mark.asyncio
async def test_complete_is_idempotent(store, done_job, analysis_result):
    _complete_pipeline_pending_optin(done_job.id, analysis_result, store)
    _complete_pipeline_pending_optin(done_job.id, analysis_result, store)  # first-write-wins
    # store 에 entry 하나 (재호출 무영향)
    assert store.get(done_job.id) is not None

@pytest.mark.asyncio
async def test_clean_report_is_redacted_json(store, done_job, analysis_result):
    _complete_pipeline_pending_optin(done_job.id, analysis_result, store)
    import json
    parsed = json.loads(store.get(done_job.id).clean_report)
    # PII placeholder ($PARTY_N$) 사용 가정
    if parsed.get("cards"):
        text = parsed["cards"][0]["paragraphs"][0]["text"]
        assert "홍길동" not in text  # 평문 PII 없음
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: store idempotency 검증
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-8 §7.1 의 timeout 30분 = OptInStore TTL = 1군데 정의 (T2-15)

## Implementation pointer

- spec-8 §7.1: done → OptInStore 등록 + 30min timeout
- spec-5 D-2: clean_report 안에 평문 PII 없음. parties 만 별도 필드.
- 호출 시점 = `run_pipeline` 의 finalizing 직후, `_mark_done` 직전
- `clean_report` = `analysis_result.report.model_dump_json()` — 이미 PII redacted (compare/assemble 가 placeholder 사용)
- parties = `analysis_result.parties` — extract 단계의 당사자 이름 (redacted 되기 전 원본)
