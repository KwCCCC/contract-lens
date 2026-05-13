from __future__ import annotations

from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe

from sqlalchemy import func
from sqlmodel import Session, select

from app.db import engine
from app.models.cost_event import CostEvent
from app.models.package_token import PackageToken

MAX_MESSAGES = 50
TTL = timedelta(hours=24)


def create_package_token() -> str:
    token = token_urlsafe(24)
    with Session(engine) as s:
        pkg = PackageToken(token=token, expires_at=datetime.now(UTC) + TTL)
        s.add(pkg)
        s.commit()
    return token


def verify_package_token(token: str) -> PackageToken | None:
    with Session(engine) as s:
        pkg = s.exec(select(PackageToken).where(PackageToken.token == token)).one_or_none()
        if pkg is None:
            return None
        expires = pkg.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if expires < datetime.now(UTC):
            return None
        return pkg


def count_used_messages(package_id: str) -> int:
    with Session(engine) as s:
        count = s.exec(
            select(func.count()).select_from(CostEvent).where(
                CostEvent.stage == "chatbot",
                CostEvent.package_id == package_id,
            )
        ).one()
        return int(count)
