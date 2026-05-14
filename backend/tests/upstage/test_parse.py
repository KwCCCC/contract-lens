import inspect
from pathlib import Path

import httpx
import pytest

from app.upstage import parse as parse_module
from app.upstage.parse import ParsedDocument, parse


async def test_parse_returns_parsed_document(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "sample.pdf"
    sample.write_bytes(b"%PDF-1.4 stub")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "pages": [{"paragraphs": [{"text": "계약서 본문"}]}],
                "has_table": True,
                "has_stamp": False,
                "has_handwriting": False,
            },
        )

    monkeypatch.setattr(parse_module, "_transport", httpx.MockTransport(handler))
    result = await parse(sample)
    assert isinstance(result, ParsedDocument)
    assert result.has_table is True
    assert result.has_stamp is False
    assert len(result.pages) == 1


def test_parse_signature_file_path() -> None:
    sig = inspect.signature(parse)
    assert "file_path" in sig.parameters
    assert sig.parameters["file_path"].annotation is Path


async def test_parse_retries_on_5xx(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "sample.pdf"
    sample.write_bytes(b"%PDF stub")
    count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal count
        count += 1
        return httpx.Response(500, text="boom")

    monkeypatch.setattr(parse_module, "_transport", httpx.MockTransport(handler))
    monkeypatch.setattr(parse_module, "_RATE_LIMIT_BACKOFF_BASE_SEC", 0.0)
    with pytest.raises(httpx.HTTPStatusError):
        await parse(sample)
    assert count == 4


async def test_parse_4xx_does_not_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "sample.pdf"
    sample.write_bytes(b"%PDF stub")
    count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal count
        count += 1
        return httpx.Response(422, json={"detail": "bad"})

    monkeypatch.setattr(parse_module, "_transport", httpx.MockTransport(handler))
    with pytest.raises(httpx.HTTPStatusError):
        await parse(sample)
    assert count == 1


async def test_parse_propagates_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "sample.pdf"
    sample.write_bytes(b"%PDF stub")

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("slow", request=request)

    monkeypatch.setattr(parse_module, "_transport", httpx.MockTransport(handler))
    with pytest.raises(httpx.TimeoutException):
        await parse(sample)


def test_normalize_element_text_paragraph_collapses_wrap() -> None:
    """paragraph element 의 시각적 줄바꿈은 공백으로 합쳐진다 (진짜 문단은 별 element)."""
    out = parse_module._normalize_element_text(
        "paragraph",
        {"text": "근로계약을 체결한\n다.", "markdown": "근로계약을 체결한\n다."},
    )
    assert out == "근로계약을 체결한 다."
    assert "\n" not in out


def test_normalize_element_text_list_keeps_item_breaks() -> None:
    """list element 는 markdown 의 '- ' 마커 기준으로 항목 경계를 보존한다."""
    out = parse_module._normalize_element_text(
        "list",
        {
            "text": "1. 첫째 항목\n2. 둘째 항목",
            "markdown": "- 1. 첫째 항목\n- 2. 둘째 항목\n",
        },
    )
    assert out == "1. 첫째 항목\n2. 둘째 항목"


def test_normalize_element_text_list_collapses_wrap_within_item() -> None:
    """list 항목 내부의 wrap 줄바꿈은 합쳐지고 항목 구분만 남는다."""
    out = parse_module._normalize_element_text(
        "list",
        {
            "text": "...",
            "markdown": "- 1. 아주 긴 첫째 항목이\n줄바꿈됨\n- 2. 둘째 항목\n",
        },
    )
    assert out == "1. 아주 긴 첫째 항목이 줄바꿈됨\n2. 둘째 항목"


def test_normalize_element_text_table_unchanged() -> None:
    """table 은 별도 범위 — content.text 원문 유지."""
    raw = "| 구분 | 내용 |\n| --- | --- |\n| 월 보수 | 3,500,000원 |"
    out = parse_module._normalize_element_text("table", {"text": raw})
    assert out == raw


async def test_parse_collapses_paragraph_wrap_from_elements(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """elements 응답 경로에서 paragraph wrap 줄바꿈이 제거된 채 ParsedDocument 로."""
    sample = tmp_path / "sample.pdf"
    sample.write_bytes(b"%PDF-1.4 stub")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "elements": [
                    {
                        "category": "paragraph",
                        "page": 1,
                        "content": {
                            "text": "근로계약을 체결한\n다.",
                            "markdown": "근로계약을 체결한\n다.",
                        },
                    }
                ]
            },
        )

    monkeypatch.setattr(parse_module, "_transport", httpx.MockTransport(handler))
    result = await parse(sample)
    para_texts = [p["text"] for p in result.pages[0].paragraphs]
    assert para_texts == ["근로계약을 체결한 다."]
