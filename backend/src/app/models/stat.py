from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models._base import utcnow


class Stat(SQLModel, table=True):
    __tablename__ = "stats"

    id: str = Field(primary_key=True)
    dimension_key: str = Field(index=True)
    industry: str = Field(index=True)
    year: int
    value: str = Field(description="JSON-encoded value with unit")
    source: str
    created_at: datetime = Field(default_factory=utcnow)
