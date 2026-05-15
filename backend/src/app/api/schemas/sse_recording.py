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
    events: list[SseRecordingEvent] = Field(..., description="ts_ms 비감소 순서 (동일 값 허용)")

    @model_validator(mode="after")
    def _check_monotonic(self) -> SseRecording:
        last = -1
        for ev in self.events:
            if ev.ts_ms < last:
                raise ValueError("events ts_ms must be monotonic non-decreasing")
            last = ev.ts_ms
        return self
