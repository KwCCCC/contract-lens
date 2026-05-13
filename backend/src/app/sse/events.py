from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.api.schemas.report import ReportResponse
from app.models.job import JobStage


class StageEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["stage"] = "stage"
    seq: int
    stage: JobStage
    stage_label: str
    total_items: int | None = None
    started_at: datetime


class ProgressEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["progress"] = "progress"
    seq: int
    stage: JobStage
    item_id: str | None = None
    item_label: str | None = None
    item_status: Literal["queued", "running", "done", "failed"] | None = None
    item_substep: str | None = None
    items_done: int | None = None
    items_total: int | None = None


class DoneEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["done"] = "done"
    seq: int
    job_id: str
    report_id: str | None = None
    report: ReportResponse


class ErrorEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["error"] = "error"
    seq: int
    code: str
    stage: JobStage | None = None
    item_id: str | None = None
    message: str


class CancelledEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["cancelled"] = "cancelled"
    seq: int


SseEvent = Annotated[
    StageEvent | ProgressEvent | DoneEvent | ErrorEvent | CancelledEvent,
    Field(discriminator="type"),
]
