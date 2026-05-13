from datetime import datetime

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models._base import utcnow


class CostEvent(SQLModel, table=True):
    __tablename__ = "cost_events"
    __table_args__ = (
        Index("idx_cost_events_created_api", "created_at", "api"),
        Index("idx_cost_events_created_stage", "created_at", "stage"),
        Index("idx_cost_events_package_id", "package_id"),
    )

    id: int | None = Field(default=None, primary_key=True)
    job_id: str | None = Field(default=None, foreign_key="jobs.id")
    stage: str
    mode: str
    api: str
    model: str
    input_tokens: int = Field(default=0)
    output_tokens: int = Field(default=0)
    cost_usd: float = Field(default=0.0)
    latency_ms: int = Field(default=0)
    package_id: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow)
