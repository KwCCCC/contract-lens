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
