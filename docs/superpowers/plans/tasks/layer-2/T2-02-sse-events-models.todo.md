---
name: T2-02-sse-events-models
layer: 2
spec_refs: [spec-10 §7.2, spec-8 §3.2]
depends_on: [T2-01-report-response-models]
status: todo
---

# T2-02 — StageEvent Annotated Discriminated Union 5종

**Goal:** `sse/events.py` 에 5종 StageEvent (Stage / Progress / Done / Error / Cancelled) Pydantic 모델 + `Annotated[Union[...], Discriminator("event")]` + SSE event name (`stage`, `progress`, `done`, `error`, `cancelled`) 와 1:1 매핑.

## Files

- Create: `backend/src/app/sse/__init__.py`, `backend/src/app/sse/events.py`
- Create: `backend/tests/sse/__init__.py`, `backend/tests/sse/test_events.py`

## Acceptance test

```python
# tests/sse/test_events.py
from pydantic import TypeAdapter
from app.sse.events import (
    StageEvent, StageEnter, StageProgress, StageDone, StageError, StageCancelled,
    StageEventUnion,
)

adapter = TypeAdapter(StageEventUnion)

def test_stage_enter_roundtrip():
    e = StageEnter(event="stage", job_id="j-1", seq=1, stage="parsing")
    parsed = adapter.validate_python(e.model_dump())
    assert isinstance(parsed, StageEnter)
    assert parsed.stage == "parsing"

def test_progress_event():
    e = StageProgress(event="progress", job_id="j-1", seq=2, stage="retrieving", item_id="card-1", state="running")
    parsed = adapter.validate_python(e.model_dump())
    assert parsed.state == "running"

def test_done_event_has_report():
    e = StageDone(event="done", job_id="j-1", seq=99, report_url="/reports/j-1")
    parsed = adapter.validate_python(e.model_dump())
    assert parsed.event == "done"

def test_error_event_problem_details():
    e = StageError(event="error", job_id="j-1", seq=50, problem={"type": "about:blank", "title": "x", "status": 500})
    parsed = adapter.validate_python(e.model_dump())
    assert parsed.problem["status"] == 500

def test_cancelled_event():
    e = StageCancelled(event="cancelled", job_id="j-1", seq=51)
    parsed = adapter.validate_python(e.model_dump())
    assert parsed.event == "cancelled"

def test_discriminator_chooses_correct_subclass():
    raw = {"event": "stage", "job_id": "j-1", "seq": 1, "stage": "classifying"}
    parsed = adapter.validate_python(raw)
    assert isinstance(parsed, StageEnter)
```

## DoD

- [ ] G-1: 6 test 통과
- [ ] G-2: N/A
- [ ] G-3: mypy strict + ruff clean. `event: Literal["stage"]` 등 모든 discriminator 필드 Literal
- [ ] G-4: spec-10 §7.2 의 5 이벤트 = `grep -c "^class Stage" events.py` == 5

## Implementation pointer

- spec-10 §7.2: SSE event name + payload schema
- spec-8 §3.2: 9 stage = `Literal["queued","parsing","classifying","extracting","retrieving","comparing","finalizing","done","failed","cancelled"]`
- `StageEventUnion = Annotated[Union[StageEnter, StageProgress, StageDone, StageError, StageCancelled], Discriminator("event")]`
- 모든 모델 공통 필드: `job_id: str`, `seq: int` (pub/sub dedup)
- StageProgress 는 retrieving stage 의 per-item — `item_id: str`, `state: Literal["running","done"]`
