import inspect
from pathlib import Path

import httpx
import pytest

from app.upstage import extract as extract_module
from app.upstage.errors import UpstageSchemaMismatch
from app.upstage.extract import ExtractedFields, extract
from app.upstage.schemas import ContractType, build_extract_schema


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
                    "monthly_salary": "3000000",
                }
            },
        )

    monkeypatch.setattr(extract_module, "_transport", httpx.MockTransport(handler))
    schema = build_extract_schema(ContractType.LABOR_REGULAR)
    result = await extract(sample, schema)
    assert isinstance(result, ExtractedFields)
    assert result.fields["employer_name"] == "주식회사 가나다"


def test_build_schema_for_labor_regular() -> None:
    schema = build_extract_schema(ContractType.LABOR_REGULAR)
    assert "employer_name" in schema["properties"]
    assert "monthly_salary" in schema["properties"]
    assert "working_hours" in schema["properties"]


def test_build_schema_for_labor_fixed_term() -> None:
    schema = build_extract_schema(ContractType.LABOR_FIXED_TERM)
    assert "contract_period_end" in schema["properties"]


def test_build_schema_for_labor_part_time() -> None:
    schema = build_extract_schema(ContractType.LABOR_PART_TIME)
    assert "hourly_wage" in schema["properties"]
    assert "weekly_hours" in schema["properties"]


def test_extract_signature() -> None:
    sig = inspect.signature(extract)
    assert sig.parameters["file_path"].annotation is Path


async def test_extract_raises_schema_mismatch_when_fields_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "c.pdf"
    sample.write_bytes(b"%PDF stub")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": True})

    monkeypatch.setattr(extract_module, "_transport", httpx.MockTransport(handler))
    schema = build_extract_schema(ContractType.LABOR_REGULAR)
    with pytest.raises(UpstageSchemaMismatch):
        await extract(sample, schema)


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
    schema = build_extract_schema(ContractType.LABOR_REGULAR)
    with pytest.raises(httpx.HTTPStatusError):
        await extract(sample, schema)
    assert count == 4
