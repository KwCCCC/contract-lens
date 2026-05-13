from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models._base import utcnow, uuid4_hex


class Report(SQLModel, table=True):
    __tablename__ = "reports"

    id: str = Field(default_factory=uuid4_hex, primary_key=True)
    sha256: str | None = Field(default=None, index=True)
    clean_report: str = Field(description="JSON-encoded ReportResponse")
    created_at: datetime = Field(default_factory=utcnow, index=True)
