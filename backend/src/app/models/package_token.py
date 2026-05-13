from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models._base import utcnow, uuid4_hex


class PackageToken(SQLModel, table=True):
    __tablename__ = "package_tokens"

    id: str = Field(default_factory=uuid4_hex, primary_key=True)
    token: str = Field(index=True, unique=True)
    package_kind: str = Field(default="labor_grievance")
    created_at: datetime = Field(default_factory=utcnow)
    expires_at: datetime
