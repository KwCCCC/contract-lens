from datetime import datetime

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models._base import utcnow


class Sample(SQLModel, table=True):
    __tablename__ = "samples"
    __table_args__ = (Index("idx_samples_prebaked_report", "prebaked_report_id"),)

    id: str = Field(primary_key=True)
    title: str
    industry: str
    description: str
    prebaked_report_id: str | None = Field(default=None, foreign_key="reports.id")
    risk_summary: str
    display_order: int = Field(default=0, index=True)
    sse_recording_path: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow)
