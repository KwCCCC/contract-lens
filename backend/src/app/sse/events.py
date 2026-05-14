from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal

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


class AgentStartedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent_started"] = "agent_started"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    started_at: datetime


class AgentSubtaskStartedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent_subtask_started"] = "agent_subtask_started"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    subtask_id: str
    label: str
    total: int | None = None


class AgentSubtaskProgressEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent_subtask_progress"] = "agent_subtask_progress"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    subtask_id: str
    current: int
    total: int


class AgentSubtaskDoneEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent_subtask_done"] = "agent_subtask_done"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    subtask_id: str
    duration_ms: int


class AgentMessageEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent_message"] = "agent_message"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    body: dict[str, Any]
    ts: datetime


class AgentDoneEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent_done"] = "agent_done"
    seq: int
    cell_id: str
    agent_id: Literal["a", "b", "judge", "verifier"]
    duration_ms: int
    status: Literal["ok", "failed"]


class AgentVerdictEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent_verdict"] = "agent_verdict"
    seq: int
    cell_id: str
    verdict: Literal["pass", "rewrite", "fail"]
    flags: list[str]


class AgentRewriteEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent_rewrite"] = "agent_rewrite"
    seq: int
    cell_id: str
    attempt: int


SseEvent = Annotated[
    StageEvent
    | ProgressEvent
    | DoneEvent
    | ErrorEvent
    | CancelledEvent
    | AgentStartedEvent
    | AgentSubtaskStartedEvent
    | AgentSubtaskProgressEvent
    | AgentSubtaskDoneEvent
    | AgentMessageEvent
    | AgentDoneEvent
    | AgentVerdictEvent
    | AgentRewriteEvent,
    Field(discriminator="type"),
]
