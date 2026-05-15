from __future__ import annotations

from decimal import Decimal
from typing import Any

import httpx
import pytest

from app.upstage import client as client_module
from app.upstage import pricing as pricing_module
from app.upstage.client import _upstage_call
from app.upstage.pricing import PRICE_TABLE, _extract_usage, _price


def test_price_returns_decimal() -> None:
    p = _price("parse", {"pages": 3})
    assert isinstance(p, Decimal)
    assert p > 0


def test_price_chat_uses_tokens() -> None:
    p = _price("chat", {"prompt_tokens": 1000, "completion_tokens": 500})
    assert p > 0
    assert isinstance(p, Decimal)


def test_extract_usage_parse() -> None:
    response: dict[str, Any] = {"pages": [{}, {}, {}]}
    u = _extract_usage("parse", response)
    assert u["pages"] == 3


def test_extract_usage_chat() -> None:
    response: dict[str, Any] = {"usage": {"prompt_tokens": 10, "completion_tokens": 5}}
    u = _extract_usage("chat", response)
    assert u["prompt_tokens"] == 10
    assert u["completion_tokens"] == 5


def test_price_table_covers_all_apis() -> None:
    for api in ("parse", "extract", "chat", "embed"):
        assert api in PRICE_TABLE


async def test_cost_event_inserted_after_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    inserted: list[dict[str, Any]] = []

    async def fake_insert(event: dict[str, Any]) -> None:
        inserted.append(event)

    monkeypatch.setattr(pricing_module, "insert_cost_event", fake_insert)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "usage": {"prompt_tokens": 1, "completion_tokens": 1},
                "choices": [{"message": {"content": "x"}}],
            },
        )

    monkeypatch.setattr(client_module, "_global_transport", httpx.MockTransport(handler))
    await _upstage_call(
        "chat",
        cost_stage="compare",
        cost_mode="live",
        cost_job_id="J-1",
        cost_model="solar-pro2",
        json_body={"messages": []},
    )
    assert len(inserted) == 1
    assert inserted[0]["api"] == "chat"
    assert inserted[0]["stage"] == "compare"
    assert inserted[0]["job_id"] == "J-1"
    assert isinstance(inserted[0]["cost_usd"], float)


async def test_cost_event_db_insert(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    from sqlmodel import Session, SQLModel, create_engine, select

    from app.models.cost_event import CostEvent

    db_path = tmp_path / "cost.db"
    test_engine = create_engine(f"sqlite:///{db_path}")
    SQLModel.metadata.create_all(test_engine)
    monkeypatch.setattr(pricing_module, "engine", test_engine)

    await pricing_module.insert_cost_event(
        {
            "stage": "compare",
            "mode": "live",
            "api": "chat",
            "model": "solar-pro2",
            "input_tokens": 10,
            "output_tokens": 5,
            "cost_usd": Decimal("0.0025"),
            "latency_ms": 123,
        }
    )

    with Session(test_engine) as session:
        rows = session.exec(select(CostEvent)).all()
        assert len(rows) == 1
        assert rows[0].api == "chat"
        assert rows[0].stage == "compare"
        assert rows[0].input_tokens == 10
