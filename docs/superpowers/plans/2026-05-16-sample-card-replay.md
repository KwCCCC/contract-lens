# Sample card SSE replay Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** SampleCard 클릭 시 실제 분석과 동일한 cell × agent timeline 을 재생하도록, 백엔드 SSE 녹화 capture·노출 + 프론트 replay hook + SampleCard 동선 전환을 구현한다.

**Architecture:** prebake 시점에 `RecordingPublisher` 가 SSE 이벤트를 wall-clock 기준으로 캡처하여 `seed/prebaked_sse/<sample_id>.json` 으로 저장한다. 런타임에는 `GET /api/v1/samples/{id}` 가 녹화를 inline 으로 내려보내고, 프론트는 `useRecordedStream` 이 `setTimeout` 으로 events 를 진짜 timing 그대로 dispatch 하여 reducer 의 `recorded_replay` 케이스를 통해 streaming 과 동일한 UI 변화를 일으킨다. SampleCard 는 클릭 시 single sample + report 를 동시에 prefetch 한 뒤 `/analyze/sample-<id>` 로 navigate 한다.

**Tech Stack:** Backend = FastAPI, SQLModel, Alembic, Pydantic v2. Frontend = React, react-router-dom, @tanstack/react-query, Vitest.

**Spec:** `docs/superpowers/specs/2026-05-16-sample-card-replay-design.md`

---

## File Structure

### 백엔드

| 분류 | 경로 | 책임 |
|------|------|------|
| 새 모듈 | `backend/src/app/prebake/sse_capture.py` | `RecordingPublisher` (SsePublisher subclass), `dump_recording`, `load_recording_from_path` |
| 새 스키마 | `backend/src/app/api/schemas/sse_recording.py` | `SseRecordingEvent`, `SseRecording` Pydantic 모델 |
| 수정 | `backend/src/app/api/schemas/sample.py` | `SampleMeta` 변경 없음. `SampleDetail(SampleMeta)` 추가 (sse_recording 필드 포함) |
| 수정 | `backend/src/app/models/sample.py` | `sse_recording_path: str \| None` 컬럼 추가 |
| 새 migration | `backend/alembic/versions/0004_samples_sse_recording_path.py` | `samples.sse_recording_path` 컬럼 add |
| 수정 | `backend/src/app/api/endpoints/samples.py` | `get_sample` 응답을 `SampleDetail` 로 확장하고 path → 파일 → inline 직렬화 |
| 수정 | `backend/src/app/prebake/sample_cli.py` | `--no-mock` 경로에 capturing publisher 주입 + dump 호출 |
| 수정 | `backend/src/app/prebake/load_prebaked.py` | `seed/prebaked_sse/*.json` 스캔 후 `sse_recording_path` upsert |
| 새 fixture 디렉토리 | `backend/seed/prebaked_sse/` | sample 별 녹화 JSON (T14 에서 채움) |

### 프론트엔드

| 분류 | 경로 | 책임 |
|------|------|------|
| 수정 | `frontend/src/api/openapi.ts` | (자동 생성. T6 후 재생성) |
| 수정 | `frontend/src/api/queries.ts` | `useSampleDetail(id)` query 추가 |
| 수정 | `frontend/src/features/analyze/state.ts` | `recorded_replay` AnalyzeState variant + reducer case |
| 새 모듈 | `frontend/src/features/analyze/useRecordedStream.ts` | recording events 를 setTimeout 으로 시간 순 dispatch |
| 수정 | `frontend/src/features/analyze/useAnalyze.ts` | `deriveInitialState` 에 recorded_replay 분기 + useRecordedStream 호출 |
| 수정 | `frontend/src/features/analyze/AnalyzePage.tsx` | `recorded_replay` 케이스를 `streaming` 과 동일한 view 로 렌더 |
| 수정 | `frontend/src/features/landing/SampleCard.tsx` | onClick 을 prefetch + navigate(/analyze/...) 로 교체. sse_recording 없으면 기존 동작 fallback |

### 테스트

| 경로 | 대상 |
|------|------|
| `backend/tests/prebake/test_sse_capture.py` | `RecordingPublisher` 캡처 + `dump_recording` 직렬화 |
| `backend/tests/api/test_samples_endpoint.py` (보강) | list 응답에 sse_recording 미포함, single 응답에 inline 포함 |
| `backend/tests/prebake/test_load_prebaked.py` (보강) | `seed/prebaked_sse/` 스캔 시 path upsert |
| `frontend/src/features/analyze/__tests__/state.test.ts` (보강) | reducer recorded_replay 케이스 |
| `frontend/src/features/analyze/__tests__/useRecordedStream.test.ts` | hook 의 timing 정확성 + cleanup |
| `frontend/src/features/landing/__tests__/SampleCard.test.tsx` (보강) | sse_recording 있/없 두 동선 |

---

## Task 1: SseRecording Pydantic 스키마

**Files:**
- Create: `backend/src/app/api/schemas/sse_recording.py`
- Test: `backend/tests/api/schemas/test_sse_recording.py`

- [ ] **Step 1: 실패 테스트 작성**

```python
# backend/tests/api/schemas/test_sse_recording.py
from app.api.schemas.sse_recording import SseRecording, SseRecordingEvent


def test_sse_recording_event_roundtrip() -> None:
    e = SseRecordingEvent(ts_ms=123, type="stage", payload={"stage": "parsing"})
    dumped = e.model_dump()
    assert dumped == {"ts_ms": 123, "type": "stage", "payload": {"stage": "parsing"}}


def test_sse_recording_requires_monotonic_ts_ms() -> None:
    SseRecording(
        captured_at="2026-05-16T00:00:00Z",
        duration_ms=200,
        events=[
            SseRecordingEvent(ts_ms=0, type="stage", payload={}),
            SseRecordingEvent(ts_ms=100, type="stage", payload={}),
        ],
    )
    import pytest

    with pytest.raises(ValueError, match="monotonic"):
        SseRecording(
            captured_at="2026-05-16T00:00:00Z",
            duration_ms=200,
            events=[
                SseRecordingEvent(ts_ms=100, type="stage", payload={}),
                SseRecordingEvent(ts_ms=50, type="stage", payload={}),
            ],
        )
```

- [ ] **Step 2: 실패 확인**

Run: `uv run pytest backend/tests/api/schemas/test_sse_recording.py -v`
Expected: ImportError (모듈 없음)

- [ ] **Step 3: 스키마 구현**

```python
# backend/src/app/api/schemas/sse_recording.py
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SseRecordingEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ts_ms: int = Field(..., ge=0, description="capture 시작 0 기준 wall-clock offset (ms)")
    type: str = Field(..., description="SSE wire event 타입")
    payload: dict[str, Any] = Field(..., description="SSE wire event payload")


class SseRecording(BaseModel):
    model_config = ConfigDict(extra="forbid")

    captured_at: datetime = Field(..., description="녹화 시작 시각")
    duration_ms: int = Field(..., ge=0, description="총 길이")
    events: list[SseRecordingEvent] = Field(..., description="ts_ms 오름차순")

    @model_validator(mode="after")
    def _check_monotonic(self) -> "SseRecording":
        last = -1
        for ev in self.events:
            if ev.ts_ms < last:
                raise ValueError("events ts_ms must be monotonic non-decreasing")
            last = ev.ts_ms
        return self
```

- [ ] **Step 4: 통과 확인**

Run: `uv run pytest backend/tests/api/schemas/test_sse_recording.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: lint + 커밋**

```bash
cd backend && uv run ruff check src/app/api/schemas/sse_recording.py tests/api/schemas/test_sse_recording.py && uv run mypy --strict src/app/api/schemas/sse_recording.py
git add backend/src/app/api/schemas/sse_recording.py backend/tests/api/schemas/test_sse_recording.py
git commit -m "feat(sse-recording): SseRecording/SseRecordingEvent 스키마 추가"
```

---

## Task 2: RecordingPublisher (SSE 캡처)

**Files:**
- Create: `backend/src/app/prebake/sse_capture.py`
- Test: `backend/tests/prebake/test_sse_capture.py`

- [ ] **Step 1: 실패 테스트 작성**

```python
# backend/tests/prebake/test_sse_capture.py
import asyncio
from datetime import datetime, timezone

from app.prebake.sse_capture import RecordingPublisher
from app.sse.events import StageEvent


def test_recording_publisher_captures_all_events() -> None:
    pub = RecordingPublisher(now_fn=lambda: 0.0)
    times = iter([0.0, 0.5, 1.234])

    async def run() -> None:
        pub.set_now_fn(lambda: next(times))
        await pub.publish("job-x", StageEvent(stage="queued", stage_label="대기"))
        await pub.publish("job-x", StageEvent(stage="parsing", stage_label="파싱"))
        await pub.publish("job-x", StageEvent(stage="extracting", stage_label="추출"))

    asyncio.run(run())

    rec = pub.snapshot()
    assert rec.duration_ms == 1234
    assert [e.ts_ms for e in rec.events] == [0, 500, 1234]
    assert rec.events[0].type == "stage"
    assert rec.events[0].payload["stage"] == "queued"


def test_recording_publisher_ignores_other_job_ids_filter() -> None:
    pub = RecordingPublisher(target_job_id="keep")
    times = iter([0.0, 0.1, 0.2])
    pub.set_now_fn(lambda: next(times))

    async def run() -> None:
        await pub.publish("keep", StageEvent(stage="queued", stage_label="대기"))
        await pub.publish("drop", StageEvent(stage="parsing", stage_label="파싱"))
        await pub.publish("keep", StageEvent(stage="extracting", stage_label="추출"))

    asyncio.run(run())
    rec = pub.snapshot()
    assert len(rec.events) == 2
    assert rec.events[0].payload["stage"] == "queued"
    assert rec.events[1].payload["stage"] == "extracting"
```

- [ ] **Step 2: 실패 확인**

Run: `uv run pytest backend/tests/prebake/test_sse_capture.py -v`
Expected: ImportError

- [ ] **Step 3: 구현**

```python
# backend/src/app/prebake/sse_capture.py
from __future__ import annotations

from datetime import datetime, timezone
from time import monotonic
from typing import Callable

from app.api.schemas.sse_recording import SseRecording, SseRecordingEvent
from app.sse.events import SseEvent
from app.sse.pubsub import SsePublisher


class RecordingPublisher(SsePublisher):
    """SSE 이벤트를 in-memory 로 캡처. 기존 publish 동작 (history/subscriber) 도 유지."""

    def __init__(
        self,
        *,
        target_job_id: str | None = None,
        now_fn: Callable[[], float] | None = None,
        max_queue: int = 128,
    ) -> None:
        super().__init__(max_queue=max_queue)
        self._target_job_id = target_job_id
        self._now_fn: Callable[[], float] = now_fn or monotonic
        self._start_ts: float | None = None
        self._captured_at = datetime.now(timezone.utc)
        self._events: list[SseRecordingEvent] = []

    def set_now_fn(self, fn: Callable[[], float]) -> None:
        self._now_fn = fn

    async def publish(self, job_id: str, event: SseEvent) -> None:
        if self._target_job_id is None or job_id == self._target_job_id:
            now = self._now_fn()
            if self._start_ts is None:
                self._start_ts = now
            ts_ms = int((now - self._start_ts) * 1000)
            payload = event.model_dump(mode="json")
            event_type = payload.pop("type", event.__class__.__name__.lower())
            self._events.append(
                SseRecordingEvent(ts_ms=ts_ms, type=str(event_type), payload=payload)
            )
        await super().publish(job_id, event)

    def snapshot(self) -> SseRecording:
        duration = self._events[-1].ts_ms if self._events else 0
        return SseRecording(
            captured_at=self._captured_at,
            duration_ms=duration,
            events=list(self._events),
        )
```

- [ ] **Step 4: 통과 확인**

Run: `uv run pytest backend/tests/prebake/test_sse_capture.py -v`
Expected: PASS

만약 SseEvent.model_dump 의 discriminator field 이름이 "type" 이 아니면 위 `payload.pop("type", ...)` 가 무동작이 됨. 테스트에서 `rec.events[0].type == "stage"` 가 fail 하면 events.py 의 discriminator field 명을 확인하여 조정.

- [ ] **Step 5: lint + 커밋**

```bash
cd backend && uv run ruff check src/app/prebake/sse_capture.py tests/prebake/test_sse_capture.py && uv run mypy --strict src/app/prebake/sse_capture.py
git add backend/src/app/prebake/sse_capture.py backend/tests/prebake/test_sse_capture.py
git commit -m "feat(sse-capture): RecordingPublisher 추가 (SSE 이벤트 in-memory capture)"
```

---

## Task 3: dump_recording / load_recording_from_path

**Files:**
- Modify: `backend/src/app/prebake/sse_capture.py`
- Modify: `backend/tests/prebake/test_sse_capture.py`

- [ ] **Step 1: 실패 테스트 추가**

```python
# backend/tests/prebake/test_sse_capture.py 끝에 추가
from pathlib import Path
import json

from app.prebake.sse_capture import dump_recording, load_recording_from_path


def test_dump_and_load_recording_roundtrip(tmp_path: Path) -> None:
    pub = RecordingPublisher()
    times = iter([0.0, 0.2])
    pub.set_now_fn(lambda: next(times))

    async def run() -> None:
        await pub.publish("job-x", StageEvent(stage="queued", stage_label="대기"))
        await pub.publish("job-x", StageEvent(stage="parsing", stage_label="파싱"))

    import asyncio
    asyncio.run(run())

    out = tmp_path / "sample-x.json"
    dump_recording(pub.snapshot(), out, sample_id="sample-x")

    loaded = load_recording_from_path(out)
    assert loaded.duration_ms == 200
    assert len(loaded.events) == 2

    raw = json.loads(out.read_text(encoding="utf-8"))
    assert raw["sample_id"] == "sample-x"
    assert raw["events"][1]["ts_ms"] == 200
```

- [ ] **Step 2: 실패 확인**

Run: `uv run pytest backend/tests/prebake/test_sse_capture.py::test_dump_and_load_recording_roundtrip -v`
Expected: ImportError on `dump_recording`

- [ ] **Step 3: 구현 추가**

```python
# backend/src/app/prebake/sse_capture.py 끝에 추가
import json
from pathlib import Path


def dump_recording(recording: SseRecording, out_path: Path, *, sample_id: str) -> None:
    payload = {
        "sample_id": sample_id,
        **recording.model_dump(mode="json"),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_recording_from_path(path: Path) -> SseRecording:
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw.pop("sample_id", None)
    return SseRecording.model_validate(raw)
```

- [ ] **Step 4: 통과 확인**

Run: `uv run pytest backend/tests/prebake/test_sse_capture.py -v`
Expected: PASS (all)

- [ ] **Step 5: 커밋**

```bash
cd backend && uv run ruff check src/app/prebake/sse_capture.py && uv run mypy --strict src/app/prebake/sse_capture.py
git add backend/src/app/prebake/sse_capture.py backend/tests/prebake/test_sse_capture.py
git commit -m "feat(sse-capture): dump_recording / load_recording_from_path 추가"
```

---

## Task 4: Sample 모델 + Alembic migration

**Files:**
- Modify: `backend/src/app/models/sample.py`
- Create: `backend/alembic/versions/0004_samples_sse_recording_path.py`

- [ ] **Step 1: 모델 컬럼 추가**

```python
# backend/src/app/models/sample.py — 기존 클래스에 1줄 추가
class Sample(SQLModel, table=True):
    __tablename__ = "samples"
    __table_args__ = (Index("idx_samples_prebaked_report", "prebaked_report_id"),)

    id: str = Field(primary_key=True)
    title: str
    industry: str
    description: str
    prebaked_report_id: str | None = Field(default=None, foreign_key="reports.id")
    risk_summary: str
    display_order: int = Field(default=0, index=True)
    sse_recording_path: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow)
```

- [ ] **Step 2: Alembic migration 작성**

```python
# backend/alembic/versions/0004_samples_sse_recording_path.py
"""samples.sse_recording_path

Revision ID: 0004_samples_sse_recording_path
Revises: 0003_strip_lawyer_cta_from_reports
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_samples_sse_recording_path"
down_revision = "0003_strip_lawyer_cta_from_reports"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("samples", sa.Column("sse_recording_path", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("samples", "sse_recording_path")
```

- [ ] **Step 3: migration 실행 + 모델 인지 테스트**

```bash
cd backend && uv run alembic upgrade head
uv run pytest tests/test_models.py -v
```

Expected: migration head 이동 + 기존 모델 테스트 통과

- [ ] **Step 4: 커밋**

```bash
git add backend/src/app/models/sample.py backend/alembic/versions/0004_samples_sse_recording_path.py
git commit -m "feat(samples): sse_recording_path 컬럼 추가 + migration"
```

---

## Task 5: load_prebaked 가 seed/prebaked_sse 스캔

**Files:**
- Modify: `backend/src/app/prebake/load_prebaked.py`
- Modify: `backend/tests/prebake/test_load_prebaked.py`

- [ ] **Step 1: 실패 테스트 추가**

```python
# backend/tests/prebake/test_load_prebaked.py 에 추가
def test_load_prebaked_populates_sse_recording_path(tmp_path, session_factory):
    # arrange: seed/prebaked_sse/<id>.json 가 존재 → sample row 의 sse_recording_path 갱신
    seed_dir = tmp_path / "prebaked_sse"
    seed_dir.mkdir()
    (seed_dir / "sample-A.json").write_text("{}", encoding="utf-8")

    with session_factory() as s:
        s.add(Sample(id="sample-A", title="t", industry="i", description="d", risk_summary="r"))
        s.commit()

    from app.prebake.load_prebaked import load_prebaked_sse_paths
    n = load_prebaked_sse_paths(session_factory, seed_dir=seed_dir)
    assert n == 1

    with session_factory() as s:
        row = s.get(Sample, "sample-A")
        assert row is not None
        assert row.sse_recording_path is not None
        assert row.sse_recording_path.endswith("sample-A.json")
```

(session_factory / Sample fixture 가 없으면 기존 conftest 패턴 따라 추가)

- [ ] **Step 2: 실패 확인**

Run: `uv run pytest backend/tests/prebake/test_load_prebaked.py -v`
Expected: ImportError

- [ ] **Step 3: 구현 추가**

```python
# backend/src/app/prebake/load_prebaked.py 에 추가
def load_prebaked_sse_paths(session_factory, *, seed_dir: Path | None = None) -> int:
    seed_dir = seed_dir or (BACKEND_DIR / "seed" / "prebaked_sse")
    if not seed_dir.exists():
        return 0
    n = 0
    with session_factory() as session:
        for jf in sorted(seed_dir.glob("*.json")):
            sample_id = jf.stem
            row = session.get(Sample, sample_id)
            if row is None:
                continue
            row.sse_recording_path = str(jf.resolve())
            session.add(row)
            n += 1
        session.commit()
    return n
```

main entrypoint 에도 호출 추가:

```python
def main() -> None:
    ...
    with session_factory() as session:
        n_reports = load_prebaked_reports(session)
        n_samples = load_prebaked_samples(session)
    n_sse = load_prebaked_sse_paths(session_factory)
    print(f"OK prebaked reports={n_reports} samples={n_samples} sse={n_sse}")
```

(기존 함수 시그니처에 맞춰 조정. 기존 main 의 호출 순서 보존)

- [ ] **Step 4: 통과 확인**

Run: `uv run pytest backend/tests/prebake/test_load_prebaked.py -v`

- [ ] **Step 5: 커밋**

```bash
git add backend/src/app/prebake/load_prebaked.py backend/tests/prebake/test_load_prebaked.py
git commit -m "feat(prebake): load_prebaked_sse_paths 추가 (seed/prebaked_sse 스캔)"
```

---

## Task 6: GET /api/v1/samples/{id} 응답 확장

**Files:**
- Modify: `backend/src/app/api/schemas/sample.py`
- Modify: `backend/src/app/api/endpoints/samples.py`
- Modify: `backend/tests/api/test_samples_endpoint.py`

- [ ] **Step 1: 실패 테스트 추가**

```python
# backend/tests/api/test_samples_endpoint.py 에 추가
def test_get_sample_inlines_sse_recording_when_available(client, sample_factory, tmp_path):
    rec_path = tmp_path / "sample-Z.json"
    rec_path.write_text(json.dumps({
        "sample_id": "sample-Z",
        "captured_at": "2026-05-16T00:00:00+00:00",
        "duration_ms": 200,
        "events": [
            {"ts_ms": 0, "type": "stage", "payload": {"stage": "queued"}},
            {"ts_ms": 200, "type": "stage", "payload": {"stage": "parsing"}},
        ],
    }), encoding="utf-8")
    sample_factory(id="sample-Z", sse_recording_path=str(rec_path))

    r = client.get("/api/v1/samples/sample-Z")
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == "sample-Z"
    assert body["sse_recording"] is not None
    assert body["sse_recording"]["duration_ms"] == 200
    assert len(body["sse_recording"]["events"]) == 2


def test_get_sample_returns_null_recording_when_path_missing(client, sample_factory):
    sample_factory(id="sample-N", sse_recording_path=None)
    r = client.get("/api/v1/samples/sample-N")
    assert r.status_code == 200
    assert r.json()["sse_recording"] is None


def test_list_samples_does_not_include_sse_recording(client, sample_factory, tmp_path):
    rec_path = tmp_path / "sample-Z.json"
    rec_path.write_text(json.dumps({
        "sample_id": "sample-Z",
        "captured_at": "2026-05-16T00:00:00+00:00",
        "duration_ms": 0,
        "events": [],
    }), encoding="utf-8")
    sample_factory(id="sample-Z", sse_recording_path=str(rec_path))

    r = client.get("/api/v1/samples")
    assert r.status_code == 200
    items = r.json()
    for item in items:
        assert "sse_recording" not in item
```

- [ ] **Step 2: 실패 확인**

Run: `uv run pytest backend/tests/api/test_samples_endpoint.py -v`
Expected: 새 3건 FAIL (응답에 sse_recording 키 없음)

- [ ] **Step 3: 스키마 + 엔드포인트 변경**

```python
# backend/src/app/api/schemas/sample.py 에 추가
from app.api.schemas.sse_recording import SseRecording


class SampleDetail(SampleMeta):
    sse_recording: SseRecording | None = Field(
        default=None,
        description="prebake 시 캡처된 SSE 녹화 (없으면 null)",
    )
```

```python
# backend/src/app/api/endpoints/samples.py 변경
from pathlib import Path

from app.api.schemas.sample import SampleDetail, SampleMeta
from app.api.schemas.sse_recording import SseRecording
from app.prebake.sse_capture import load_recording_from_path


def _to_meta(row: Sample) -> SampleMeta:
    return SampleMeta(
        id=row.id,
        title=row.title,
        industry=row.industry,
        description=row.description,
        prebaked_report_id=row.prebaked_report_id,
        risk_summary=row.risk_summary,
    )


def _to_detail(row: Sample) -> SampleDetail:
    recording: SseRecording | None = None
    if row.sse_recording_path:
        p = Path(row.sse_recording_path)
        if p.exists():
            try:
                recording = load_recording_from_path(p)
            except Exception:
                recording = None
    return SampleDetail(
        **_to_meta(row).model_dump(),
        sse_recording=recording,
    )


@router.get("/{sample_id}", response_model=SampleDetail, operation_id="samples_get")
def get_sample(sample_id: str, session: SessionDep) -> SampleDetail:
    row = session.get(Sample, sample_id)
    if row is None:
        raise HTTPException(status_code=404, detail="sample_not_found")
    return _to_detail(row)
```

`list_samples` 는 그대로 `SampleMeta` 반환.

- [ ] **Step 4: 통과 확인**

Run: `uv run pytest backend/tests/api/test_samples_endpoint.py -v`

- [ ] **Step 5: OpenAPI 재생성 + 커밋**

```bash
cd backend && uv run python -m app.prebake.seed_cli --dry-run > /dev/null  # 모듈 import 확인
# OpenAPI dump 갱신 (CI 가 검증)
uv run pytest tests/prebake/test_openapi_dump.py -v --update-snapshots || true
git add backend/src/app/api/schemas/sample.py backend/src/app/api/endpoints/samples.py backend/tests/api/test_samples_endpoint.py
git add -A backend/seed/openapi*.json 2>/dev/null || true
git commit -m "feat(samples): GET /samples/{id} 에 sse_recording inline 응답"
```

---

## Task 7: sample_cli --no-mock 에 capturing publisher 주입

**Files:**
- Modify: `backend/src/app/prebake/sample_cli.py`
- Modify: `backend/tests/prebake/test_sample_cli.py` (보강)

- [ ] **Step 1: 실패 테스트 추가**

```python
# backend/tests/prebake/test_sample_cli.py 에 추가
def test_no_mock_writes_sse_recording_file(tmp_seed_dir, fake_pipeline):
    """--no-mock 경로에서 pipeline 실행 후 seed/prebaked_sse/<id>.json 이 생성된다."""
    fake_pipeline.simulate_events([
        ("stage", {"stage": "queued", "stage_label": "대기"}),
        ("stage", {"stage": "parsing", "stage_label": "파싱"}),
    ])

    from app.prebake.sample_cli import run_for_sample
    run_for_sample(sample_id="sample-T", mock=False, seed_dir=tmp_seed_dir)

    sse_file = tmp_seed_dir / "prebaked_sse" / "sample-T.json"
    assert sse_file.exists()
    payload = json.loads(sse_file.read_text())
    assert payload["sample_id"] == "sample-T"
    assert len(payload["events"]) == 2
```

(fake_pipeline / tmp_seed_dir fixture 는 기존 sample_cli 테스트 패턴을 따름. 기존 시그니처에 맞춰 조정)

- [ ] **Step 2: 실패 확인**

Run: `uv run pytest backend/tests/prebake/test_sample_cli.py::test_no_mock_writes_sse_recording_file -v`

- [ ] **Step 3: sample_cli 변경**

`run_for_sample` 의 `--no-mock` 경로에서 publisher 를 `RecordingPublisher` 로 교체:

```python
# backend/src/app/prebake/sample_cli.py 의 publisher 생성 지점 (기존 SsePublisher() 호출 위치)
from app.prebake.sse_capture import RecordingPublisher, dump_recording

if not mock:
    publisher = RecordingPublisher(target_job_id=job_id)
else:
    publisher = SsePublisher()

# ... 기존 pipeline 실행 ...

if isinstance(publisher, RecordingPublisher):
    sse_out = (seed_dir / "prebaked_sse" / f"{sample_id}.json")
    dump_recording(publisher.snapshot(), sse_out, sample_id=sample_id)
```

기존 sample_cli 의 publisher 인자 흐름에 맞춰 정확한 변수명·주입 지점 조정 (테스트 작성 시 검증).

- [ ] **Step 4: 통과 확인**

Run: `uv run pytest backend/tests/prebake/test_sample_cli.py -v`

- [ ] **Step 5: 커밋**

```bash
git add backend/src/app/prebake/sample_cli.py backend/tests/prebake/test_sample_cli.py
git commit -m "feat(prebake): sample_cli --no-mock 에 RecordingPublisher 주입"
```

---

## Task 8: Frontend SseRecording 타입 + useSampleDetail query

**Files:**
- Modify: `frontend/src/api/queries.ts`
- Test: `frontend/src/__tests__/queries.test.ts` (보강. 없으면 생성)

- [ ] **Step 1: openapi.ts 재생성**

```bash
cd frontend && pnpm run gen:openapi  # 또는 프로젝트의 spec 동기화 스크립트
```

(스크립트 명이 다르면 `package.json` 확인. 결과로 `frontend/src/api/openapi.ts` 가 sse_recording 필드 포함)

- [ ] **Step 2: useSampleDetail 추가**

```ts
// frontend/src/api/queries.ts 에 추가
export type SampleDetail = components["schemas"]["SampleDetail"];
export type SseRecording = components["schemas"]["SseRecording"];
export type SseRecordingEvent = components["schemas"]["SseRecordingEvent"];

export const useSampleDetail = (sampleId: string) =>
  useQuery({
    queryKey: ["sample", sampleId] as const,
    queryFn: async () => {
      const { data } = await api.GET("/api/v1/samples/{sample_id}", {
        params: { path: { sample_id: sampleId } },
      });
      return data!;
    },
    enabled: Boolean(sampleId),
  });
```

- [ ] **Step 3: 타입체크**

Run: `cd frontend && pnpm typecheck`

- [ ] **Step 4: 커밋**

```bash
git add frontend/src/api/queries.ts frontend/src/api/openapi.ts
git commit -m "feat(frontend): useSampleDetail + SseRecording 타입"
```

---

## Task 9: Reducer `recorded_replay` 상태 + streaming 핸들러 재사용

**Files:**
- Modify: `frontend/src/features/analyze/state.ts`
- Modify: `frontend/src/features/analyze/__tests__/state.test.ts`

- [ ] **Step 1: 실패 테스트 추가**

```ts
// frontend/src/features/analyze/__tests__/state.test.ts 에 추가
describe("recorded_replay state", () => {
  const baseRecorded: AnalyzeState = {
    status: "recorded_replay",
    sampleId: "sample-A",
    reportId: "r-1",
    fileName: "샘플",
    recording: { captured_at: new Date().toISOString(), duration_ms: 1000, events: [] },
    stage: "queued",
    stageLabel: "대기",
    progress: [],
    itemsDone: null,
    itemsTotal: null,
    isCatchUpPending: false,
    cells: [],
    active_cell_index: null,
    prep_started_at: 0,
    prep_ended_at: null,
    prep_duration_ms: null,
  };

  it("CELL_STARTED 가 streaming 과 동일하게 처리됨", () => {
    const next = analyzeReducer(baseRecorded, {
      type: "CELL_STARTED",
      cell_id: "c1",
      cell_index: 0,
      title: "제1조",
      clause_ref: "1",
    });
    expect(next.status).toBe("recorded_replay");
    if (next.status === "recorded_replay") {
      expect(next.cells.length).toBe(1);
      expect(next.active_cell_index).toBe(0);
    }
  });

  it("SSE_DONE_PERSISTED 이 tier1_redirect 로 전이", () => {
    const next = analyzeReducer(baseRecorded, {
      type: "SSE_DONE_PERSISTED",
      reportId: "r-1",
    });
    expect(next.status).toBe("tier1_redirect");
  });
});
```

- [ ] **Step 2: 실패 확인**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/state.test.ts`
Expected: 새 케이스 FAIL

- [ ] **Step 3: state.ts 변경**

`AnalyzeState` union 에 추가:

```ts
| {
    status: "recorded_replay";
    sampleId: string;
    reportId: string;
    fileName: string;
    recording: SseRecording;
    stage: JobStage;
    stageLabel: string;
    progress: ProgressItem[];
    itemsDone: number | null;
    itemsTotal: number | null;
    isCatchUpPending: false;
    cells: CellSlice[];
    active_cell_index: number | null;
    prep_started_at: number;
    prep_ended_at: number | null;
    prep_duration_ms: number | null;
  }
```

(`SseRecording` import: `import type { SseRecording } from "@/api/queries";`)

reducer 의 streaming 케이스에서 SSE event 처리부를 함수로 추출:

```ts
type StreamingLike = Extract<AnalyzeState, { status: "streaming" | "recorded_replay" }>;

function applyStreamingEvent(state: StreamingLike, event: AnalyzeEvent): StreamingLike {
  if (event.type === "SSE_STAGE") {
    const PREP: JobStage[] = ["queued", "format_conversion", "validate_post_conversion"];
    const wasPrep = PREP.includes(state.stage);
    const isPrep = PREP.includes(event.stage);
    const prepJustEnded = wasPrep && !isPrep && state.prep_ended_at === null;
    return {
      ...state,
      stage: event.stage,
      stageLabel: event.stageLabel,
      isCatchUpPending: false,
      prep_ended_at: prepJustEnded ? event.now : state.prep_ended_at,
      prep_duration_ms: prepJustEnded ? event.now - state.prep_started_at : state.prep_duration_ms,
    };
  }
  if (event.type === "SSE_PROGRESS") {
    if (event.item) {
      return {
        ...state,
        progress: mergeProgress(state.progress, event.item),
        itemsDone: event.itemsDone,
        itemsTotal: event.itemsTotal,
        isCatchUpPending: false,
      };
    }
    return { ...state, itemsDone: event.itemsDone, itemsTotal: event.itemsTotal, isCatchUpPending: false };
  }
  if (event.type === "CELL_STARTED") {
    const nextCells = applyCellStarted(state.cells, event);
    const idx = nextCells.findIndex((c) => c.cell_id === event.cell_id);
    return { ...state, cells: nextCells, active_cell_index: idx };
  }
  if (event.type === "CELL_DONE") {
    return { ...state, cells: applyCellDone(state.cells, event) };
  }
  if (event.type === "AGENT_STARTED") {
    const nextCells = applyAgentStarted(state.cells, event);
    const idx = nextCells.findIndex((c) => c.cell_id === event.cell_id);
    return { ...state, cells: nextCells, active_cell_index: idx >= 0 ? idx : state.active_cell_index };
  }
  if (event.type === "AGENT_SUBTASK_STARTED") return { ...state, cells: applyAgentSubtaskStarted(state.cells, event) };
  if (event.type === "AGENT_SUBTASK_PROGRESS") return { ...state, cells: applyAgentSubtaskProgress(state.cells, event) };
  if (event.type === "AGENT_SUBTASK_DONE") return { ...state, cells: applyAgentSubtaskDone(state.cells, event) };
  if (event.type === "AGENT_MESSAGE") return { ...state, cells: applyAgentMessage(state.cells, event) };
  if (event.type === "AGENT_DONE") return { ...state, cells: applyAgentDone(state.cells, event) };
  if (event.type === "AGENT_VERDICT") return { ...state, cells: applyAgentVerdict(state.cells, event) };
  if (event.type === "AGENT_REWRITE") return { ...state, cells: applyAgentRewrite(state.cells, event) };
  return state;
}
```

reducer 의 `streaming` 케이스를 `return applyStreamingEvent(state, event);` 로 단순화 (단, `SSE_DONE_PERSISTED`/`SSE_DONE_INLINE`/`SSE_ERROR`/`SSE_CANCELLED`/`CANCEL_CLICKED`/`GONE` 처리는 streaming 케이스에만 남김).

`recorded_replay` 케이스:

```ts
case "recorded_replay": {
  if (event.type === "SSE_DONE_PERSISTED") return { status: "tier1_redirect", reportId: event.reportId };
  if (event.type === "SSE_DONE_INLINE") return { status: "tier1_redirect", reportId: state.reportId };
  return applyStreamingEvent(state, event);
}
```

- [ ] **Step 4: 통과 확인**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/state.test.ts`
Expected: 전체 PASS

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/features/analyze/state.ts frontend/src/features/analyze/__tests__/state.test.ts
git commit -m "feat(analyze): recorded_replay state + streaming 핸들러 공유"
```

---

## Task 10: useRecordedStream hook

**Files:**
- Create: `frontend/src/features/analyze/useRecordedStream.ts`
- Create: `frontend/src/features/analyze/__tests__/useRecordedStream.test.ts`

- [ ] **Step 1: 실패 테스트 작성**

```ts
// frontend/src/features/analyze/__tests__/useRecordedStream.test.ts
import { act, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { useRecordedStream } from "../useRecordedStream";
import type { AnalyzeState, AnalyzeEvent } from "../state";
import type { SseRecording } from "@/api/queries";

const recording: SseRecording = {
  captured_at: "2026-05-16T00:00:00+00:00",
  duration_ms: 500,
  events: [
    { ts_ms: 0, type: "stage", payload: { stage: "queued", stage_label: "대기" } },
    { ts_ms: 200, type: "stage", payload: { stage: "parsing", stage_label: "파싱" } },
    { ts_ms: 500, type: "done_persisted", payload: { report_id: "r-1" } },
  ],
};

const baseState: AnalyzeState = {
  status: "recorded_replay",
  sampleId: "sample-A",
  reportId: "r-1",
  fileName: "샘플",
  recording,
  stage: "queued",
  stageLabel: "대기",
  progress: [],
  itemsDone: null,
  itemsTotal: null,
  isCatchUpPending: false,
  cells: [],
  active_cell_index: null,
  prep_started_at: 0,
  prep_ended_at: null,
  prep_duration_ms: null,
};

describe("useRecordedStream", () => {
  it("events 를 ts_ms 순서대로 dispatch", () => {
    vi.useFakeTimers();
    const dispatched: AnalyzeEvent[] = [];
    const dispatch = (e: AnalyzeEvent) => { dispatched.push(e); };

    renderHook(() => useRecordedStream(baseState, dispatch));

    expect(dispatched.length).toBe(0);
    act(() => { vi.advanceTimersByTime(0); });
    expect(dispatched.length).toBe(1);
    act(() => { vi.advanceTimersByTime(200); });
    expect(dispatched.length).toBe(2);
    act(() => { vi.advanceTimersByTime(500); });
    expect(dispatched.length).toBe(3);
    vi.useRealTimers();
  });

  it("unmount 시 남은 timeout cancel", () => {
    vi.useFakeTimers();
    const dispatched: AnalyzeEvent[] = [];
    const { unmount } = renderHook(() => useRecordedStream(baseState, (e) => dispatched.push(e)));
    unmount();
    act(() => { vi.advanceTimersByTime(2000); });
    expect(dispatched.length).toBe(0);
    vi.useRealTimers();
  });

  it("status 가 recorded_replay 가 아니면 무동작", () => {
    vi.useFakeTimers();
    const dispatched: AnalyzeEvent[] = [];
    renderHook(() =>
      useRecordedStream({ status: "idle" }, (e) => dispatched.push(e)),
    );
    act(() => { vi.advanceTimersByTime(1000); });
    expect(dispatched.length).toBe(0);
    vi.useRealTimers();
  });
});
```

- [ ] **Step 2: 실패 확인**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/useRecordedStream.test.ts`
Expected: ImportError

- [ ] **Step 3: 구현**

```ts
// frontend/src/features/analyze/useRecordedStream.ts
import { useEffect, useRef } from "react";
import type { Dispatch } from "react";

import type { SseRecordingEvent } from "@/api/queries";

import { mapSseEventToAction } from "./sseMapper";
import type { AnalyzeEvent, AnalyzeState } from "./state";

export function useRecordedStream(
  state: AnalyzeState,
  dispatch: Dispatch<AnalyzeEvent>,
): void {
  const timersRef = useRef<ReturnType<typeof setTimeout>[]>([]);
  const recording = state.status === "recorded_replay" ? state.recording : null;
  const recordingId = recording ? recording.captured_at + ":" + recording.duration_ms : null;

  useEffect(() => {
    if (recording === null) return;

    const events: SseRecordingEvent[] = recording.events;
    const timers = events.map((ev) =>
      setTimeout(() => {
        const action = mapSseEventToAction({ type: ev.type, ...ev.payload } as unknown as Parameters<typeof mapSseEventToAction>[0]);
        if (action === null) return;
        if (Array.isArray(action)) action.forEach(dispatch);
        else dispatch(action);
      }, ev.ts_ms),
    );
    timersRef.current = timers;

    return () => {
      timers.forEach(clearTimeout);
      timersRef.current = [];
    };
  }, [recordingId]);  // dispatch 는 안정. recording 식별자만 의존
}
```

(sseMapper 의 입력 형식과 wire event 형식이 다르면 어댑터 한 줄 추가. 기존 SSE handler 가 어떤 shape 로 events 를 만들어 mapSseEventToAction 에 전달하는지 확인 후 매칭. 테스트에서 검증)

- [ ] **Step 4: 통과 확인**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/useRecordedStream.test.ts`

- [ ] **Step 5: 커밋**

```bash
git add frontend/src/features/analyze/useRecordedStream.ts frontend/src/features/analyze/__tests__/useRecordedStream.test.ts
git commit -m "feat(analyze): useRecordedStream hook (녹화 SSE 1x 재생)"
```

---

## Task 11: useAnalyze.deriveInitialState 확장 + useRecordedStream 호출

**Files:**
- Modify: `frontend/src/features/analyze/useAnalyze.ts`

- [ ] **Step 1: 변경**

```ts
// frontend/src/features/analyze/useAnalyze.ts
import { useRecordedStream } from "./useRecordedStream";
import type { SampleDetail, ReportResponse } from "@/api/queries";

export type RecordedReplayNavState = {
  recordedReplay: true;
  sampleId: string;
  reportId: string;
  fileName: string;
};

export type TierOneNavState =
  | { tier1: true; reportId: string; fileName: string }
  | RecordedReplayNavState;

function deriveInitialState(
  jobIdFromUrl: string,
  navState: TierOneNavState | null,
  cachedReport: ReportResponse | null,
  cachedSample: SampleDetail | null,
): AnalyzeState {
  if (
    navState && "recordedReplay" in navState && navState.recordedReplay &&
    cachedSample?.sse_recording &&
    cachedReport
  ) {
    return {
      status: "recorded_replay",
      sampleId: navState.sampleId,
      reportId: navState.reportId,
      fileName: navState.fileName,
      recording: cachedSample.sse_recording,
      stage: "queued",
      stageLabel: "분석 요청 접수",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      isCatchUpPending: false,
      cells: [],
      active_cell_index: null,
      prep_started_at: Date.now(),
      prep_ended_at: null,
      prep_duration_ms: null,
    };
  }
  // 기존 tier1 분기는 업로드 모달 cache hit 진입점이 있으므로 유지
  if (navState && "tier1" in navState && navState.tier1 && cachedReport) {
    return {
      status: "tier1_fake",
      jobId: jobIdFromUrl,
      reportId: navState.reportId,
      reportInline: cachedReport,
      stage: "queued",
      stageLabel: "분석 요청 접수",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      fileName: navState.fileName,
      completedAt: new Date(),
    };
  }
  if (jobIdFromUrl) {
    return {
      status: "streaming",
      jobId: jobIdFromUrl,
      stage: "queued",
      stageLabel: "재연결 중",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      isCatchUpPending: true,
      cells: [],
      active_cell_index: null,
      prep_started_at: Date.now(),
      prep_ended_at: null,
      prep_duration_ms: null,
    };
  }
  return idleState;
}
```

`useAnalyze` 본문:

```ts
export function useAnalyze(jobIdFromUrl: string) {
  const location = useLocation();
  const queryClient = useQueryClient();
  const navState = (location.state ?? null) as TierOneNavState | null;

  const reportId =
    navState && ("reportId" in navState) ? navState.reportId : "";
  const sampleId =
    navState && "recordedReplay" in navState && navState.recordedReplay
      ? navState.sampleId
      : "";

  const cachedReport = reportId
    ? queryClient.getQueryData<ReportResponse>(["report", reportId]) ?? null
    : null;
  const cachedSample = sampleId
    ? queryClient.getQueryData<SampleDetail>(["sample", sampleId]) ?? null
    : null;

  const [state, dispatch] = useReducer(
    analyzeReducer,
    null,
    () => deriveInitialState(jobIdFromUrl, navState, cachedReport, cachedSample),
  );

  // 기존 SSE effect 는 그대로
  // 추가:
  useRecordedStream(state, dispatch);

  // ... 기존 코드
}
```

- [ ] **Step 2: 타입체크 + 기존 테스트**

Run: `cd frontend && pnpm typecheck && pnpm test src/features/analyze`
Expected: PASS

- [ ] **Step 3: 커밋**

```bash
git add frontend/src/features/analyze/useAnalyze.ts
git commit -m "feat(analyze): recorded_replay 진입 분기 + useRecordedStream 통합"
```

---

## Task 12: AnalyzePage 가 recorded_replay 를 streaming 과 동일하게 렌더

**Files:**
- Modify: `frontend/src/features/analyze/AnalyzePage.tsx`

- [ ] **Step 1: 변경**

기존 streaming 케이스의 view 컴포넌트를 `recorded_replay` 에서도 재사용. 84 line 근처의 union 타입을 확장:

```ts
// 기존
state: Extract<AnalyzeState, { status: "streaming" | "cancel_requested" | "tier1_fake" }>;
// 변경
state: Extract<AnalyzeState, { status: "streaming" | "cancel_requested" | "recorded_replay" }>;
```

200 line 근처의 switch 에 `case "recorded_replay":` 를 추가하여 streaming 과 동일한 view 호출:

```tsx
case "recorded_replay":
  return <StreamingView state={state} ... />;  // streaming 케이스와 같은 컴포넌트
```

`tier1_redirect` 케이스에서 useNavigate 로 `/report/${state.reportId}` 로 이동하는 로직이 이미 있는지 확인. 없으면 추가:

```tsx
case "tier1_redirect": {
  useEffect(() => { navigate(`/report/${state.reportId}`, { replace: true }); }, [state.reportId]);
  return null;
}
```

- [ ] **Step 2: 타입체크**

Run: `cd frontend && pnpm typecheck`

- [ ] **Step 3: 커밋**

```bash
git add frontend/src/features/analyze/AnalyzePage.tsx
git commit -m "feat(analyze): recorded_replay 를 streaming 과 동일 view 로 렌더"
```

---

## Task 13: SampleCard onClick 변경 + fallback

**Files:**
- Modify: `frontend/src/features/landing/SampleCard.tsx`
- Modify: `frontend/src/features/landing/__tests__/SampleCard.test.tsx`

- [ ] **Step 1: 실패 테스트 보강**

```tsx
// SampleCard.test.tsx 에 추가
it("sse_recording 이 있는 sample 은 /analyze 로 navigate 한다", async () => {
  const navigate = vi.fn();
  vi.mocked(useNavigate).mockReturnValue(navigate);
  const qc = new QueryClient();
  qc.setQueryData(["sample", "sample-A"], {
    id: "sample-A", title: "A", industry: "i", description: "d",
    prebaked_report_id: "r-A", risk_summary: "안내",
    sse_recording: { captured_at: "...", duration_ms: 100, events: [] },
  });
  qc.setQueryData(["report", "r-A"], { report_id: "r-A" });

  render(
    <QueryClientProvider client={qc}>
      <SampleCard sample={{ id: "sample-A", prebaked_report_id: "r-A", title: "A", industry: "i", description: "d", risk_summary: "안내" }} />
    </QueryClientProvider>,
  );
  fireEvent.click(screen.getByRole("button"));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith(
    "/analyze/sample-sample-A",
    expect.objectContaining({ state: expect.objectContaining({ recordedReplay: true, reportId: "r-A" }) }),
  ));
});

it("sse_recording 이 없으면 /report 로 직행한다 (fallback)", async () => {
  const navigate = vi.fn();
  vi.mocked(useNavigate).mockReturnValue(navigate);
  const qc = new QueryClient();
  qc.setQueryData(["sample", "sample-B"], {
    id: "sample-B", prebaked_report_id: "r-B", sse_recording: null,
    title: "B", industry: "i", description: "d", risk_summary: "안내",
  });

  render(/* ... */);
  fireEvent.click(screen.getByRole("button"));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith("/report/r-B"));
});
```

- [ ] **Step 2: 구현**

```tsx
// frontend/src/features/landing/SampleCard.tsx
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { api } from "@/api/client";
import type { SampleDetail, ReportResponse } from "@/api/queries";

// 안에서:
const navigate = useNavigate();
const qc = useQueryClient();
const [busy, setBusy] = useState(false);

const handleClick = async () => {
  if (!sample.prebaked_report_id || busy) return;
  setBusy(true);
  try {
    const [detail] = await Promise.all([
      qc.fetchQuery<SampleDetail>({
        queryKey: ["sample", sample.id],
        queryFn: async () => {
          const { data } = await api.GET("/api/v1/samples/{sample_id}", {
            params: { path: { sample_id: sample.id } },
          });
          return data!;
        },
      }),
      qc.prefetchQuery<ReportResponse>({
        queryKey: ["report", sample.prebaked_report_id],
        queryFn: async () => {
          const { data } = await api.GET("/api/v1/reports/{report_id}", {
            params: { path: { report_id: sample.prebaked_report_id! } },
          });
          return data!;
        },
      }),
    ]);
    if (detail?.sse_recording) {
      navigate(`/analyze/sample-${sample.id}`, {
        state: {
          recordedReplay: true,
          sampleId: sample.id,
          reportId: sample.prebaked_report_id,
          fileName: sample.title,
        },
      });
    } else {
      navigate(`/report/${sample.prebaked_report_id}`);
    }
  } finally {
    setBusy(false);
  }
};
```

`onClick={handleClick}` + `disabled={disabled || busy}`. cursor 와 styling 은 기존 패턴 유지.

- [ ] **Step 3: 통과 확인**

Run: `cd frontend && pnpm test src/features/landing/__tests__/SampleCard.test.tsx`

- [ ] **Step 4: 커밋**

```bash
git add frontend/src/features/landing/SampleCard.tsx frontend/src/features/landing/__tests__/SampleCard.test.tsx
git commit -m "feat(landing): SampleCard 가 /analyze recorded_replay 로 진입"
```

---

## Task 14: 실 녹화 실행 + seed commit

**Files:**
- Create: `backend/seed/prebaked_sse/<sample_id>.json` × 3

이 task 는 사용자가 직접 (Upstage API 비용 발생) 실행하는 운영 단계.

- [ ] **Step 1: 환경 점검**

```bash
cd backend && cat .env | grep UPSTAGE_API_KEY  # 키 존재 확인
```

- [ ] **Step 2: 실 prebake 실행**

```bash
cd backend && uv run python -m app.prebake.sample_cli --no-mock --rerun-only
```

(`--rerun-only` 가 없으면 적절한 옵션으로 — 기존 sample_cli 의 mode 확인 후. seed/prebaked_reports.json 재생성과 함께 prebaked_sse/*.json 도 생성됨)

- [ ] **Step 3: 결과 검증**

```bash
ls -la backend/seed/prebaked_sse/
# sample-1.json, sample-2.json, sample-3.json (또는 실제 sample id) 존재 확인
# 각 파일 크기 ~수십 KB ~ 수백 KB 예상

uv run python -c "
import json
from pathlib import Path
for p in Path('backend/seed/prebaked_sse').glob('*.json'):
    d = json.loads(p.read_text())
    types = set(e['type'] for e in d['events'])
    print(p.name, 'events=', len(d['events']), 'duration_ms=', d['duration_ms'], 'types=', sorted(types))
    assert 'done_persisted' in types or 'done_inline' in types, f'{p.name} missing terminal event'
"
```

Expected: 각 sample 에 done_persisted 또는 done_inline 종료 이벤트 + cell_started / agent_started / agent_done 다양 포함

- [ ] **Step 4: 로컬 dev 환경에서 시연 path 검증**

```bash
# 백엔드 재기동 + DB upsert
cd backend && uv run alembic upgrade head && uv run python -m app.prebake.load_prebaked
uv run uvicorn app.main:app --reload

# 다른 터미널
cd frontend && pnpm dev
```

브라우저: `http://localhost:5173` → SampleCard 클릭 → analyze 페이지에서 Image #2 같은 cell × agent UI 가 녹화 timing 그대로 진행되는지 확인 → 끝나면 /report 로 이동

- [ ] **Step 5: 커밋**

```bash
git add backend/seed/prebaked_sse/*.json
git commit -m "chore(seed): prebaked SSE recordings 추가 (3 sample)"
```

---

## Self-Review 후 확인 사항 (실행자가 plan 시작 전 1회)

1. `sseMapper.mapSseEventToAction` 의 입력 wire shape 가 `{type, ...payload}` 인지, 아니면 다른 형태인지 확인. 다르면 Task 10 의 어댑터를 정확한 shape 로 조정.
2. SsePublisher 의 `publish` 호출 인자 (`SseEvent` 객체) 의 `model_dump` 가 `type` 필드를 어떻게 노출하는지 events.py 에서 확인. Task 2 의 `payload.pop("type", ...)` 로직이 wire 와 일치하는지.
3. `seed/openapi.json` snapshot 이 있다면 Task 6 후 갱신 필요.
4. sample_cli 의 publisher 주입 지점은 기존 코드 구조에 따라 dependency injection / 직접 생성 등 다를 수 있음. Task 7 의 변경 위치는 코드 읽고 정확히 매핑.
