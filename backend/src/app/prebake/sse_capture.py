from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic

from app.api.schemas.sse_recording import SseRecording, SseRecordingEvent
from app.sse.events import SseEvent
from app.sse.pubsub import SsePublisher


class RecordingPublisher(SsePublisher):
    """SSE 이벤트를 in-memory 로 캡처. 기존 publish 동작(history/subscriber)도 유지."""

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
        self._captured_at: datetime = datetime.now(UTC)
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
