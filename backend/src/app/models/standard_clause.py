from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models._base import utcnow


class StandardClause(SQLModel, table=True):
    __tablename__ = "standard_clauses"

    id: str = Field(primary_key=True)
    base_id: str = Field(index=True)
    contract_type: str = Field(index=True)
    dimension_keys: str = Field(description="JSON list of dimension keys")
    title: str
    text: str
    source: str
    created_at: datetime = Field(default_factory=utcnow)
