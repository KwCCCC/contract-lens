from datetime import datetime

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models._base import utcnow, uuid4_hex


class AggregatedStat(SQLModel, table=True):
    __tablename__ = "aggregated_stats"
    __table_args__ = (
        Index("idx_agg_stats_filter", "industry", "year", "dimension_key"),
    )

    id: str = Field(default_factory=uuid4_hex, primary_key=True)
    dimension_key: str = Field(index=True)
    industry: str = Field(index=True)
    year: int
    sample_count: int = Field(default=0)
    distribution: str = Field(description="JSON-encoded distribution")
    created_at: datetime = Field(default_factory=utcnow)
