from __future__ import annotations

from decimal import Decimal
from typing import Any

import pytest
from sqlmodel import Session, SQLModel, create_engine, select

from app.models.cost_event import CostEvent
from app.observability.cost_repo import chatbot_stats
from app.upstage import pricing as pricing_module
from app.upstage.pricing import insert_cost_event


async def test_insert_cost_event_accepts_chatbot_stage(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = tmp_path / "cost_chatbot.db"
    test_engine = create_engine(f"sqlite:///{db_path}")
    SQLModel.metadata.create_all(test_engine)
    monkeypatch.setattr(pricing_module, "engine", test_engine)

    await insert_cost_event(
        {
            "stage": "chatbot",
            "mode": "live",
            "api": "chat",
            "model": "solar-pro-3",
            "input_tokens": 100,
            "output_tokens": 50,
            "cost_usd": Decimal("0.001"),
            "latency_ms": 1234,
        }
    )

    with Session(test_engine) as s:
        rows = list(s.exec(select(CostEvent).where(CostEvent.stage == "chatbot")))
    assert len(rows) == 1
    last = rows[0]
    assert last.stage == "chatbot"
    assert last.input_tokens == 100
    assert last.output_tokens == 50
    assert last.model == "solar-pro-3"


def test_chatbot_stats_empty(tmp_path: Any) -> None:
    db_path = tmp_path / "cost_chatbot_empty.db"
    test_engine = create_engine(f"sqlite:///{db_path}")
    SQLModel.metadata.create_all(test_engine)

    with Session(test_engine) as s:
        stats = chatbot_stats(s)
    assert stats["messages"] == 0
    assert stats["total_input_tokens"] == 0
    assert stats["total_output_tokens"] == 0
    assert stats["total_cost_usd"] == 0.0


def test_chatbot_stats_aggregates(tmp_path: Any) -> None:
    db_path = tmp_path / "cost_chatbot_agg.db"
    test_engine = create_engine(f"sqlite:///{db_path}")
    SQLModel.metadata.create_all(test_engine)

    with Session(test_engine) as s:
        s.add(
            CostEvent(
                stage="chatbot",
                mode="live",
                api="chat",
                model="solar-pro-3",
                input_tokens=100,
                output_tokens=50,
                cost_usd=0.001,
                latency_ms=500,
            )
        )
        s.add(
            CostEvent(
                stage="chatbot",
                mode="live",
                api="chat",
                model="solar-pro-3",
                input_tokens=200,
                output_tokens=80,
                cost_usd=0.002,
                latency_ms=600,
            )
        )
        s.add(
            CostEvent(
                stage="compare",
                mode="live",
                api="chat",
                model="solar-pro-3",
                input_tokens=999,
                output_tokens=999,
                cost_usd=9.999,
                latency_ms=100,
            )
        )
        s.commit()

        stats = chatbot_stats(s)

    assert stats["messages"] == 2
    assert stats["total_input_tokens"] == 300
    assert stats["total_output_tokens"] == 130
    assert abs(stats["total_cost_usd"] - 0.003) < 1e-9
