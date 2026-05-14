import json
from typing import Any

from app.upstage.chat import ChatResponse
from app.upstage.parse import ParsedDocument, _pages_from_elements
from app.upstage.text_cleanup import (
    _guard,
    clean_document,
    table_to_bullets,
)


def _chat_response(content: str) -> ChatResponse:
    return ChatResponse(content=content, usage={}, raw={})


def _fake_chat(content: str) -> Any:
    async def chat_fn(messages: list[dict[str, Any]], **kwargs: Any) -> ChatResponse:
        return _chat_response(content)

    return chat_fn


def _doc(elements: list[dict[str, Any]]) -> ParsedDocument:
    """parse() 와 동일하게 elements 경로로 pages 를 채운 ParsedDocument."""
    return ParsedDocument(
        pages=_pages_from_elements(elements),
        has_table=any(e.get("category") == "table" for e in elements),
        has_stamp=False,
        has_handwriting=False,
        raw={"elements": elements},
    )


def test_table_to_bullets_two_columns() -> None:
    md = "| 구분 | 내용 |\n| --- | --- |\n| 월 보수 | 3,500,000원 |"
    assert table_to_bullets(md) == "- 월 보수: 3,500,000원"


def test_table_to_bullets_three_columns_pairs_headers() -> None:
    md = (
        "| 구분 | 시작 | 종료 |\n"
        "| --- | --- | --- |\n"
        "| 계약기간 | 2025-01-01 | 2025-12-31 |"
    )
    assert table_to_bullets(md) == "- 계약기간: 시작 2025-01-01, 종료 2025-12-31"


def test_table_to_bullets_non_table_returns_unchanged() -> None:
    assert table_to_bullets("그냥 평범한 문단입니다.") == "그냥 평범한 문단입니다."


def test_guard_accepts_whitespace_only_change() -> None:
    assert _guard("근속연수를 곱⏎한", "근속연수를 곱한") is True


def test_guard_rejects_content_change() -> None:
    assert _guard("근속연수를 곱⏎한", "근속연수를 곱했다") is False


async def test_clean_document_applies_llm_cleanup() -> None:
    doc = _doc(
        [
            {
                "category": "paragraph",
                "page": 1,
                "content": {"text": "근로계약을 곱\n한 금액을 지급한다."},
            }
        ]
    )
    chat_fn = _fake_chat(json.dumps({"cleaned": ["근로계약을 곱한 금액을 지급한다."]}))

    cleaned = await clean_document(doc, chat_fn=chat_fn)

    para_texts = [p["text"] for p in cleaned.pages[0].paragraphs]
    assert para_texts == ["근로계약을 곱한 금액을 지급한다."]


async def test_clean_document_falls_back_when_guard_fails() -> None:
    """LLM 이 내용을 바꾸면 결정적 _normalize_element_text 로 fallback."""
    doc = _doc(
        [
            {
                "category": "paragraph",
                "page": 1,
                "content": {"text": "근로계약을 곱\n한 금액"},
            }
        ]
    )
    chat_fn = _fake_chat(json.dumps({"cleaned": ["전혀 다른 내용으로 환각된 결과"]}))

    cleaned = await clean_document(doc, chat_fn=chat_fn)

    para_texts = [p["text"] for p in cleaned.pages[0].paragraphs]
    assert para_texts == ["근로계약을 곱 한 금액"]


async def test_clean_document_falls_back_when_llm_raises() -> None:
    doc = _doc(
        [
            {
                "category": "paragraph",
                "page": 1,
                "content": {"text": "근로계약을 곱\n한 금액"},
            }
        ]
    )

    async def boom(messages: list[dict[str, Any]], **kwargs: Any) -> ChatResponse:
        raise RuntimeError("solar down")

    cleaned = await clean_document(doc, chat_fn=boom)

    para_texts = [p["text"] for p in cleaned.pages[0].paragraphs]
    assert para_texts == ["근로계약을 곱 한 금액"]


async def test_clean_document_table_uses_deterministic_bullets() -> None:
    doc = _doc(
        [
            {
                "category": "table",
                "page": 1,
                "content": {
                    "text": "구분 내용 월 보수 3,500,000원",
                    "markdown": "| 구분 | 내용 |\n| --- | --- |\n| 월 보수 | 3,500,000원 |",
                },
            }
        ]
    )

    async def never_called(messages: list[dict[str, Any]], **kwargs: Any) -> ChatResponse:
        raise AssertionError("table 은 LLM 호출하지 않는다")

    cleaned = await clean_document(doc, chat_fn=never_called)

    para_texts = [p["text"] for p in cleaned.pages[0].paragraphs]
    assert para_texts == ["- 월 보수: 3,500,000원"]


async def test_clean_document_no_elements_returns_unchanged() -> None:
    doc = ParsedDocument(
        pages=[],
        has_table=False,
        has_stamp=False,
        has_handwriting=False,
        raw={"pages": [{"paragraphs": [{"text": "본문"}]}]},
    )

    async def never_called(messages: list[dict[str, Any]], **kwargs: Any) -> ChatResponse:
        raise AssertionError("elements 없으면 LLM 호출하지 않는다")

    cleaned = await clean_document(doc, chat_fn=never_called)

    assert cleaned is doc


async def test_clean_document_falls_back_on_length_mismatch() -> None:
    doc = _doc(
        [
            {"category": "paragraph", "page": 1, "content": {"text": "첫째 곱\n한"}},
            {"category": "paragraph", "page": 1, "content": {"text": "둘째 곱\n한"}},
        ]
    )
    chat_fn = _fake_chat(json.dumps({"cleaned": ["첫째 곱한"]}))

    cleaned = await clean_document(doc, chat_fn=chat_fn)

    para_texts = [p["text"] for p in cleaned.pages[0].paragraphs]
    assert para_texts == ["첫째 곱 한", "둘째 곱 한"]
