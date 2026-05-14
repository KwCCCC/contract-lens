import inspect
from pathlib import Path

import httpx
import pytest

from app.upstage import extract as extract_module
from app.upstage.errors import UpstageSchemaMismatch
from app.upstage.extract import ExtractedFields, extract
from app.upstage.schemas import EXTRACT_SCHEMA


async def test_extract_returns_fields(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "c.pdf"
    sample.write_bytes(b"%PDF stub")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "fields": {
                    "employer_name": "주식회사 가나다",
                    "employee_name": "홍길동",
                }
            },
        )

    monkeypatch.setattr(extract_module, "_transport", httpx.MockTransport(handler))
    result = await extract(sample)
    assert isinstance(result, ExtractedFields)
    assert result.fields["employer_name"] == "주식회사 가나다"
    assert result.fields["employee_name"] == "홍길동"


def test_extract_schema_is_fixed_common() -> None:
    assert set(EXTRACT_SCHEMA["properties"]) == {"employer_name", "employee_name"}
    assert EXTRACT_SCHEMA["required"] == ["employer_name", "employee_name"]


def test_extract_signature() -> None:
    sig = inspect.signature(extract)
    assert list(sig.parameters) == ["file_path"]
    assert sig.parameters["file_path"].annotation is Path


async def test_extract_raises_schema_mismatch_when_fields_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "c.pdf"
    sample.write_bytes(b"%PDF stub")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": True})

    monkeypatch.setattr(extract_module, "_transport", httpx.MockTransport(handler))
    with pytest.raises(UpstageSchemaMismatch):
        await extract(sample)


async def test_extract_retries_on_5xx(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "c.pdf"
    sample.write_bytes(b"%PDF stub")
    count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal count
        count += 1
        return httpx.Response(500, text="boom")

    monkeypatch.setattr(extract_module, "_transport", httpx.MockTransport(handler))
    monkeypatch.setattr(extract_module, "_RATE_LIMIT_BACKOFF_BASE_SEC", 0.0)
    with pytest.raises(httpx.HTTPStatusError):
        await extract(sample)
    assert count == 4
