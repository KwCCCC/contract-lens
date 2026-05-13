from datetime import datetime

from sqlalchemy import Index
from sqlmodel import Field, SQLModel

from app.models._base import utcnow


class Stat(SQLModel, table=True):
    __tablename__ = "stats"
    __table_args__ = (
        Index("idx_stats_dim", "dimension_key"),
        Index("idx_stats_dim_year", "dimension_key", "year"),
    )

    id: str = Field(primary_key=True)
    dimension_key: str
    industry: str = Field(index=True)
    year: int
    value: str = Field(description="JSON-encoded value with unit")
    source: str
    created_at: datetime = Field(default_factory=utcnow)
