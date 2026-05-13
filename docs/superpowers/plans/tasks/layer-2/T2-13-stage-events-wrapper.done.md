---
name: T2-13-stage-events-wrapper
layer: 2
spec_refs: [spec-8 §2.5, spec-13 Q9]
depends_on: [T2-08-analyze-core, T2-05-stage-machine, T2-04-sse-pubsub]
status: todo
---

# T2-13 — _analyze_with_stage_events (core 호출 + per-stage event emit)

**Goal:** `analysis/stage_events.py` 에 `async _analyze_with_stage_events(file_path, job_id, session, broker) -> AnalysisResult` — `analyze_to_clean_report` 의 각 단계 진입 시 `_enter_stage` (DB UPDATE) + `broker.publish(StageEnter)` + retrieving stage 의 per-item `StageProgress(running)` / `StageProgress(done)` 양쪽 emit (ItemDrilldown 의 "검색 완료" source).

## Files

- Create: `backend/src/app/analysis/stage_events.py`
- Create: `backend/tests/analysis/test_stage_events.py`

## Acceptance test

```python
# tests/analysis/test_stage_events.py
import pytest
import asyncio
from app.analysis.stage_events import _analyze_with_stage_events
from app.sse.events import StageEnter, StageProgress

@pytest.mark.asyncio
async def test_emits_stage_enter_for_each_stage(monkeypatch, tmp_path, broker, session):
    _patch_upstage_pipeline_ok(monkeypatch)
    job_id = _insert_running_job(session)
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    q = await broker.subscribe(job_id)
    await _analyze_with_stage_events(pdf, job_id, session, broker)
    stages_seen = []
    while not q.empty():
        e = q.get_nowait()
        if isinstance(e, StageEnter):
            stages_seen.append(e.stage)
    # 5 stage: parsing, classifying, extracting, retrieving, comparing
    for s in ("parsing", "classifying", "extracting", "retrieving", "comparing"):
        assert s in stages_seen

@pytest.mark.asyncio
async def test_retrieving_per_item_running_and_done(monkeypatch, tmp_path, broker, session):
    _patch_upstage_pipeline_ok_with_3_clauses(monkeypatch)
    job_id = _insert_running_job(session)
    q = await broker.subscribe(job_id)
    await _analyze_with_stage_events(tmp_path / "x.pdf", job_id, session, broker)
    progresses = []
    while not q.empty():
        e = q.get_nowait()
        if isinstance(e, StageProgress):
            progresses.append(e)
    # per-item running + done = 각 card 마다 2 이벤트
    running = [p for p in progresses if p.state == "running"]
    done = [p for p in progresses if p.state == "done"]
    assert len(running) == 3
    assert len(done) == 3

@pytest.mark.asyncio
async def test_db_first_then_publish(monkeypatch, tmp_path, broker, session):
    # _enter_stage 가 publish 전에 호출되는지 (DB-first 보장)
    order = []
    orig_enter = stage_events._enter_stage
    orig_publish = broker.publish
    def _wrap_enter(*a, **kw):
        order.append("db")
        return orig_enter(*a, **kw)
    async def _wrap_publish(*a, **kw):
        order.append("publish")
        return await orig_publish(*a, **kw)
    monkeypatch.setattr(stage_events, "_enter_stage", _wrap_enter)
    broker.publish = _wrap_publish
    _patch_upstage_pipeline_ok(monkeypatch)
    job_id = _insert_running_job(session)
    await broker.subscribe(job_id)
    await _analyze_with_stage_events(tmp_path / "x.pdf", job_id, session, broker)
    # 첫 db < 첫 publish
    assert order.index("db") < order.index("publish")
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: DB-first commit → publish 순서 보장 (assertion 1 test)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-13 Q9 의 per-item running + done emit + spec-8 §2.5 의 stage event 책임 분리 (core 는 순수, wrapper 가 event)

## Implementation pointer

- spec-8 §2.5: core (순수) + wrapper (event) 의 책임 분리
- spec-13 Q9: retrieving stage 의 per-card 두 이벤트 — ItemDrilldown UI 가 "검색 중"/"검색 완료" 표시
- seq 카운터 = wrapper 가 보유 (broker 가 아님). job 별 단조 증가.
- 각 stage 진입 = `_enter_stage(session, job_id, stage)` 후 `await broker.publish(StageEnter(...))`
- 5 stage 외 finalizing/done 은 T2-14 run_pipeline 의 책임 (wrapper 는 분석 코어 단계만)
