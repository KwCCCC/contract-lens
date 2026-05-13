import inspect
from pathlib import Path

import httpx
import pytest

from app.upstage import classify as classify_module
from app.upstage.classify import classify
from app.upstage.errors import UpstageSchemaMismatch
from app.upstage.schemas import ContractType


async def test_classify_returns_contract_type(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "c.pdf"
    sample.write_bytes(b"%PDF stub")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "labor_regular"}}]},
        )

    monkeypatch.setattr(classify_module, "_transport", httpx.MockTransport(handler))
    result = await classify(sample)
    assert result == ContractType.LABOR_REGULAR


async def test_classify_unknown_label_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "c.pdf"
    sample.write_bytes(b"%PDF stub")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "unknown_xyz"}}]},
        )

    monkeypatch.setattr(classify_module, "_transport", httpx.MockTransport(handler))
    with pytest.raises(UpstageSchemaMismatch):
        await classify(sample)


def test_classify_signature() -> None:
    sig = inspect.signature(classify)
    assert sig.parameters["file_path"].annotation is Path
    assert sig.return_annotation is ContractType


async def test_classify_missing_label_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "c.pdf"
    sample.write_bytes(b"%PDF stub")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"role": "assistant"}}]})

    monkeypatch.setattr(classify_module, "_transport", httpx.MockTransport(handler))
    with pytest.raises(UpstageSchemaMismatch):
        await classify(sample)


async def test_classify_retries_on_5xx(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = tmp_path / "c.pdf"
    sample.write_bytes(b"%PDF stub")
    count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal count
        count += 1
        return httpx.Response(500, text="boom")

    monkeypatch.setattr(classify_module, "_transport", httpx.MockTransport(handler))
    monkeypatch.setattr(classify_module, "_RATE_LIMIT_BACKOFF_BASE_SEC", 0.0)
    with pytest.raises(httpx.HTTPStatusError):
        await classify(sample)
    assert count == 4
