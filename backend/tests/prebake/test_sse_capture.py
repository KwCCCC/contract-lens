from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path

from app.prebake.sse_capture import RecordingPublisher, dump_recording, load_recording_from_path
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


def test_dump_and_load_recording_roundtrip(tmp_path: Path) -> None:
    pub = RecordingPublisher()
    times = iter([0.0, 0.2])
    pub.set_now_fn(lambda: next(times))

    async def run() -> None:
        await pub.publish("job-x", _stage(0, "queued", "대기"))
        await pub.publish("job-x", _stage(1, "parsing", "파싱"))

    asyncio.run(run())

    out = tmp_path / "sample-x.json"
    dump_recording(pub.snapshot(), out, sample_id="sample-x")

    loaded = load_recording_from_path(out)
    assert loaded.duration_ms == 200
    assert len(loaded.events) == 2

    raw = json.loads(out.read_text(encoding="utf-8"))
    assert raw["sample_id"] == "sample-x"
    assert raw["events"][1]["ts_ms"] == 200
