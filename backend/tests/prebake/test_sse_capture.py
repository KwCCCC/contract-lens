from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from app.prebake.sse_capture import RecordingPublisher
from app.sse.events import StageEvent

_STARTED = datetime(2024, 1, 1, tzinfo=UTC)


def _stage(seq: int, stage: str, label: str) -> StageEvent:
    return StageEvent(seq=seq, stage=stage, stage_label=label, started_at=_STARTED)


def test_recording_publisher_captures_all_events() -> None:
    pub = RecordingPublisher()
    times = iter([0.0, 0.5, 1.234])
    pub.set_now_fn(lambda: next(times))

    async def run() -> None:
        await pub.publish("job-x", _stage(0, "queued", "대기"))
        await pub.publish("job-x", _stage(1, "parsing", "파싱"))
        await pub.publish("job-x", _stage(2, "extracting", "추출"))

    asyncio.run(run())

    rec = pub.snapshot()
    assert rec.duration_ms == 1234
    assert [e.ts_ms for e in rec.events] == [0, 500, 1234]
    assert rec.events[0].type == "stage"
    assert rec.events[0].payload["stage"] == "queued"


def test_recording_publisher_target_job_id_filter() -> None:
    pub = RecordingPublisher(target_job_id="keep")
    times = iter([0.0, 0.1, 0.2])
    pub.set_now_fn(lambda: next(times))

    async def run() -> None:
        await pub.publish("keep", _stage(0, "queued", "대기"))
        await pub.publish("drop", _stage(1, "parsing", "파싱"))
        await pub.publish("keep", _stage(2, "extracting", "추출"))

    asyncio.run(run())
    rec = pub.snapshot()
    assert len(rec.events) == 2
    assert rec.events[0].payload["stage"] == "queued"
    assert rec.events[1].payload["stage"] == "extracting"
