from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.engine import Engine

from app.services.package import (
    MAX_MESSAGES,
    TTL,
    count_used_messages,
    create_package_token,
    verify_package_token,
)


@pytest.fixture(autouse=True)
def _patch_engine(engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    import app.db
    import app.services.package as pkg_mod
    monkeypatch.setattr(app.db, "engine", engine)
    monkeypatch.setattr(pkg_mod, "engine", engine)


def test_create_and_verify_package_token(session) -> None:
    token = create_package_token()
    assert isinstance(token, str) and len(token) > 20

    pkg = verify_package_token(token)
    assert pkg is not None
    assert pkg.id
    expires = pkg.expires_at if pkg.expires_at.tzinfo else pkg.expires_at.replace(tzinfo=UTC)
    delta = (expires - datetime.now(UTC)).total_seconds()
    assert 86000 < delta <= 86400


def test_verify_package_token_returns_none_for_unknown(session) -> None:
    assert verify_package_token("invalid-token-xxxxx") is None


def test_verify_package_token_returns_none_for_expired(session) -> None:
    token = create_package_token()
    pkg = verify_package_token(token)
    assert pkg is not None
    from sqlmodel import Session, select

    from app.models.package_token import PackageToken
    from app.services import package as pkg_mod
    with Session(pkg_mod.engine) as s:
        row = s.exec(select(PackageToken).where(PackageToken.token == token)).one()
        row.expires_at = datetime.now(UTC) - timedelta(hours=1)
        s.add(row)
        s.commit()
    assert verify_package_token(token) is None


def test_count_used_messages_starts_zero(session) -> None:
    token = create_package_token()
    pkg = verify_package_token(token)
    assert pkg is not None
    assert count_used_messages(pkg.id) == 0


def test_count_used_messages_aggregates_chatbot_stage(session) -> None:
    token = create_package_token()
    pkg = verify_package_token(token)
    assert pkg is not None
    from sqlmodel import Session

    from app.models.cost_event import CostEvent
    from app.services import package as pkg_mod
    with Session(pkg_mod.engine) as s:
        s.add(CostEvent(stage="chatbot", mode="live", api="chat", model="solar-pro2",
                        input_tokens=50, output_tokens=10, cost_usd=0.001, latency_ms=100,
                        package_id=pkg.id))
        s.add(CostEvent(stage="chatbot", mode="live", api="chat", model="solar-pro2",
                        input_tokens=60, output_tokens=20, cost_usd=0.002, latency_ms=120,
                        package_id=pkg.id))
        s.add(CostEvent(stage="compare", mode="live", api="chat", model="solar-pro2",
                        input_tokens=100, output_tokens=50, cost_usd=0.003, latency_ms=200,
                        package_id=None))
        s.commit()

    assert count_used_messages(pkg.id) == 2


def test_max_messages_constant() -> None:
    assert MAX_MESSAGES == 50


def test_ttl_constant() -> None:
    assert timedelta(hours=24) == TTL
