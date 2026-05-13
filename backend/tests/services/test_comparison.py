from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock

import pytest

from app.services.classify import ClassifiedClause, ExtractedClause
from app.services.comparison import (
    COMPARE_SYSTEM_PROMPT,
    SolarComparisonOutput,
    _build_compare_user_prompt,
    run_comparing,
)
from app.services.retrieval import CollectionHit, RetrievedHits
from app.upstage.chat import ChatResponse


def _ok_response(payload: dict[str, Any]) -> ChatResponse:
    return ChatResponse(content=json.dumps(payload), usage={}, raw=payload)


def _full_payload(severity: str = "amber") -> dict[str, Any]:
    return {
        "comparable": True,
        "severity": severity,
        "summary": "표준과 차이",
        "commentary": "표준계약서 대비 차이가 있어 변호사 상담을 권합니다.",
        "comparisons": {
            "standard": {
                "relevant": True,
                "diff_text": "표준은 200만원, 본 계약은 100만원",
                "reason": None,
            },
            "precedent": {"relevant": False, "diff_text": None, "reason": "미가용"},
            "stat": {"relevant": False, "diff_text": None, "reason": "미가용"},
        },
        "highlights": [
            {"text_span": "100만원", "severity": severity, "reason": "표준 미달"}
        ],
    }


def _card(cid: str = "c-1", text: str = "월급 100만원") -> ClassifiedClause:
    return ClassifiedClause(
        clause=ExtractedClause(id=cid, clause_text=text, clause_order=1, page=1),
        dimension_keys=["wage_weekly_rest"],
    )


def _hits_with_standard() -> RetrievedHits:
    return RetrievedHits(
        standard=CollectionHit(
            base_id="b-1",
            chroma_id="b-1__wage_weekly_rest",
            metadata={"title": "임금", "dimension_key": "wage_weekly_rest"},
            document_text="월 200만원 지급",
        ),
        precedent=None,
        stat=None,
    )


def _empty_hits() -> RetrievedHits:
    return RetrievedHits(standard=None, precedent=None, stat=None)


async def test_run_comparing_returns_one_per_card(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_chat = AsyncMock(return_value=_ok_response(_full_payload()))
    monkeypatch.setattr("app.services.comparison.chat", mock_chat)

    result = await run_comparing(
        [_card("c-1"), _card("c-2", text="해고 사유 없음")],
        [_hits_with_standard(), _empty_hits()],
    )
    assert len(result) == 2
    assert all(isinstance(r, SolarComparisonOutput) for r in result)
    assert result[0].severity == "amber"
    assert result[0].comparable is True
    assert mock_chat.await_count == 2


async def test_run_comparing_passes_json_response_format(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    async def _capture(**kwargs: Any) -> ChatResponse:
        captured.update(kwargs)
        return _ok_response(_full_payload())

    monkeypatch.setattr("app.services.comparison.chat", _capture)
    await run_comparing([_card()], [_hits_with_standard()])

    assert captured["response_format"] == {"type": "json_object"}
    assert captured["model"] == "solar-pro-3"


async def test_run_comparing_empty_cards_returns_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_chat = AsyncMock(return_value=_ok_response(_full_payload()))
    monkeypatch.setattr("app.services.comparison.chat", mock_chat)
    result = await run_comparing([], [])
    assert result == []
    assert mock_chat.await_count == 0


async def test_run_comparing_incomparable_passthrough(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = _full_payload()
    payload["comparable"] = False
    payload["severity"] = "green"
    payload["comparisons"]["standard"] = {
        "relevant": False,
        "diff_text": None,
        "reason": "후보 미가용",
    }
    monkeypatch.setattr(
        "app.services.comparison.chat", AsyncMock(return_value=_ok_response(payload))
    )
    result = await run_comparing([_card()], [_empty_hits()])
    assert result[0].comparable is False
    assert result[0].comparisons.standard.relevant is False


def test_compare_prompt_contains_safety_keywords() -> None:
    rules_keywords = ["표준", "판례", "위약", "해고", "경업", "위반 의심", "변호사", "추측", "근거"]
    matches = sum(1 for kw in rules_keywords if kw in COMPARE_SYSTEM_PROMPT)
    assert matches >= 7


def test_compare_prompt_forbids_illegal_judgment_tone() -> None:
    forbidden = ["위법", "법률 위반", "불법"]
    for word in forbidden:
        assert f"'{word}'" in COMPARE_SYSTEM_PROMPT or f'"{word}"' in COMPARE_SYSTEM_PROMPT, (
            f"prompt must reference forbidden tone keyword: {word}"
        )


def test_build_user_prompt_inlines_dimension_meta() -> None:
    card = _card()
    prompt = _build_compare_user_prompt(card, _hits_with_standard())
    payload = json.loads(prompt)
    assert payload["card"]["clause_text"] == card.clause.clause_text
    assert payload["card"]["dimensions"][0]["key"] == "wage_weekly_rest"
    assert payload["card"]["dimensions"][0]["label_ko"] == "임금·주휴수당"
    assert payload["candidates"]["standard"]["document_text"].startswith("월")


def test_build_user_prompt_handles_empty_hits() -> None:
    prompt = _build_compare_user_prompt(_card(), _empty_hits())
    payload = json.loads(prompt)
    assert payload["candidates"]["standard"] is None
    assert payload["candidates"]["precedent"] is None
    assert payload["candidates"]["stat"] is None


async def test_run_comparing_zips_cards_with_retrieved(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen_texts: list[str] = []

    async def _capture(**kwargs: Any) -> ChatResponse:
        user_msg = next(
            m for m in kwargs["messages"] if m["role"] == "user"
        )["content"]
        seen_texts.append(json.loads(user_msg)["card"]["clause_text"])
        return _ok_response(_full_payload())

    monkeypatch.setattr("app.services.comparison.chat", _capture)
    cards = [_card("c-1", "first"), _card("c-2", "second")]
    hits = [_empty_hits(), _empty_hits()]
    await run_comparing(cards, hits)
    assert set(seen_texts) == {"first", "second"}
