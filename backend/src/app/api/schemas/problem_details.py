from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.models.job import JobStage
from app.upstage.errors import ErrorCode


class ProblemDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None
    code: ErrorCode
    stage: JobStage | None = None
    item_id: str | None = None
