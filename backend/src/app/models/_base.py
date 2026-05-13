from datetime import UTC, datetime
from uuid import uuid4


def utcnow() -> datetime:
    return datetime.now(UTC)


def uuid4_hex() -> str:
    return uuid4().hex
