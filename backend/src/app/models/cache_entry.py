from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models._base import utcnow


class CacheEntry(SQLModel, table=True):
    __tablename__ = "cache_entries"

    sha256: str = Field(primary_key=True)
    report_id: str = Field(foreign_key="reports.id")
    hit_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=utcnow, index=True)
