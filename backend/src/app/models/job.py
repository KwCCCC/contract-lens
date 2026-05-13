from datetime import datetime
from enum import StrEnum

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models._base import utcnow, uuid4_hex


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JobStage(StrEnum):
    QUEUED = "queued"
    FORMAT_CONVERSION = "format_conversion"
    VALIDATE_POST_CONVERSION = "validate_post_conversion"
    PARSING = "parsing"
    EXTRACTING = "extracting"
    CLASSIFYING = "classifying"
    RETRIEVING = "retrieving"
    COMPARING = "comparing"
    ASSEMBLING = "assembling"
    DONE = "done"


class Job(SQLModel, table=True):
    __tablename__ = "jobs"
    __table_args__ = (
        Index("idx_jobs_status_created", "status", "created_at"),
        Index("idx_jobs_status_optin", "status", "opt_in"),
    )

    id: str = Field(default_factory=uuid4_hex, primary_key=True)
    sha256: str | None = Field(default=None, index=True)
    status: JobStatus = Field(default=JobStatus.QUEUED, index=True)
    current_stage: JobStage = Field(default=JobStage.QUEUED)
    current_stage_started_at: datetime = Field(default_factory=utcnow)
    opt_in: bool | None = None
    consent_acknowledged_at: datetime = Field(default_factory=utcnow)
    last_error_type: str | None = None
    last_error_detail: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    last_event_seq: int = Field(default=0, nullable=False)
    report_id: str | None = Field(default=None, index=True)
    cache_key: str | None = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=utcnow)
    source_kind: str = Field(default="pdf")
