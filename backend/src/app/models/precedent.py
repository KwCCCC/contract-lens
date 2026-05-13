from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models._base import utcnow


class Precedent(SQLModel, table=True):
    __tablename__ = "precedents"

    id: str = Field(primary_key=True)
    dimension_key: str = Field(index=True)
    court: str
    decided_at: datetime
    case_no: str
    summary: str
    source: str
    created_at: datetime = Field(default_factory=utcnow)
