from datetime import UTC, datetime


def consent_acknowledged_at() -> datetime:
    return datetime.now(UTC)
