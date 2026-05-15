import pytest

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

    with pytest.raises(ValueError, match="monotonic"):
        SseRecording(
            captured_at="2026-05-16T00:00:00Z",
            duration_ms=200,
            events=[
                SseRecordingEvent(ts_ms=100, type="stage", payload={}),
                SseRecordingEvent(ts_ms=50, type="stage", payload={}),
            ],
        )


def test_sse_recording_allows_equal_ts_ms() -> None:
    rec = SseRecording(
        captured_at="2026-05-16T00:00:00Z",
        duration_ms=100,
        events=[
            SseRecordingEvent(ts_ms=100, type="stage", payload={}),
            SseRecordingEvent(ts_ms=100, type="agent_started", payload={}),
        ],
    )
    assert len(rec.events) == 2
