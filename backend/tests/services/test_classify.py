from __future__ import annotations

import json
import logging
from typing import Any
from unittest.mock import AsyncMock

import pytest

from app.services.classify import (
    CLASSIFY_SYSTEM_PROMPT,
    ClassifiedClause,
    ExtractedClause,
    NoClausesError,
    classify_dimensions,
    filter_to_cards,
    parse_classify_output,
)


def _ok_response(payload: dict[str, Any]) -> Any:
    from app.upstage.chat import ChatResponse

    return ChatResponse(content=json.dumps(payload), usage={}, raw=payload)


def _clauses() -> list[ExtractedClause]:
    return [
        ExtractedClause(id="c-1", clause_text="월급 200만원", clause_order=1, page=1),
        ExtractedClause(id="c-2", clause_text="해고 30일 전 통지", clause_order=2, page=1),
    ]


async def test_classify_returns_dimension_per_clause(monkeypatch: pytest.MonkeyPatch) -> None:
    mock_chat = AsyncMock(
        return_value=_ok_response(
            {
                "clauses": [
                    {"id": "c-1", "dimension_keys_raw": ["wage_weekly_rest"]},
                    {
                        "id": "c-2",
                        "dimension_keys_raw": ["dismissal", "severance_pay"],
                    },
                ]
            }
        )
    )
    monkeypatch.setattr("app.services.classify.chat", mock_chat)

    result = await classify_dimensions(_clauses())

    assert mock_chat.await_count == 1
    assert len(result) == 2
    assert isinstance(result[0], ClassifiedClause)
    assert result[0].dimension_keys == ["wage_weekly_rest"]
    assert result[1].dimension_keys == ["dismissal", "severance_pay"]


async def test_hallucinated_dimension_silent_dropped_with_warn(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    mock_chat = AsyncMock(
        return_value=_ok_response(
            {
                "clauses": [
                    {
                        "id": "c-1",
                        "dimension_keys_raw": [
                            "wage_weekly_rest",
                            "not_a_real_dim",
                        ],
                    },
                ]
            }
        )
    )
    monkeypatch.setattr("app.services.classify.chat", mock_chat)

    with caplog.at_level(logging.WARNING, logger="app.services.classify"):
        result = await classify_dimensions(
            [ExtractedClause(id="c-1", clause_text="x", clause_order=1, page=1)]
        )

    assert result[0].dimension_keys == ["wage_weekly_rest"]
    assert any("hallucinated" in record.message for record in caplog.records)


async def test_chat_called_with_json_mode_response_format(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    async def _capture(**kwargs: Any) -> Any:
        captured.update(kwargs)
        return _ok_response({"clauses": []})

    monkeypatch.setattr("app.services.classify.chat", _capture)

    await classify_dimensions(
        [ExtractedClause(id="c-1", clause_text="x", clause_order=1, page=1)]
    )

    assert captured["response_format"] == {"type": "json_object"}
    assert captured["model"] == "solar-pro2"
    assert any(m["role"] == "system" for m in captured["messages"])
    assert any(m["role"] == "user" for m in captured["messages"])


def test_system_prompt_contains_risk_critical_keywords() -> None:
    for kw in ["위약", "해고", "경업"]:
        assert kw in CLASSIFY_SYSTEM_PROMPT


def test_system_prompt_lists_all_ten_dimensions() -> None:
    for key in (
        "wage_weekly_rest",
        "annual_leave",
        "probation",
        "penalty_predetermined",
        "dismissal",
        "contract_period",
        "non_compete",
        "overtime_premium",
        "social_insurance",
        "severance_pay",
    ):
        assert key in CLASSIFY_SYSTEM_PROMPT


def test_parse_classify_output_handles_empty_dimensions() -> None:
    by_id = parse_classify_output(
        {"clauses": [{"id": "c-1", "dimension_keys_raw": []}]}
    )
    assert by_id == {"c-1": []}


def test_filter_to_cards_drops_unmapped_clauses() -> None:
    classified = [
        ClassifiedClause(
            clause=ExtractedClause(id="c-1", clause_text="x", clause_order=1, page=1),
            dimension_keys=["wage_weekly_rest"],
        ),
        ClassifiedClause(
            clause=ExtractedClause(id="c-2", clause_text="y", clause_order=2, page=1),
            dimension_keys=[],
        ),
    ]
    cards = filter_to_cards(classified)
    assert len(cards) == 1
    assert cards[0].clause.id == "c-1"


def test_filter_to_cards_raises_when_all_empty() -> None:
    classified = [
        ClassifiedClause(
            clause=ExtractedClause(id="c-1", clause_text="x", clause_order=1, page=1),
            dimension_keys=[],
        )
    ]
    with pytest.raises(NoClausesError) as exc:
        filter_to_cards(classified)
    assert exc.value.error_code == "analysis_no_clauses"


async def test_classify_dimensions_with_empty_clauses_returns_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_chat = AsyncMock()
    monkeypatch.setattr("app.services.classify.chat", mock_chat)
    result = await classify_dimensions([])
    assert result == []
    mock_chat.assert_not_awaited()
