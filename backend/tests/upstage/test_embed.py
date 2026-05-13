from __future__ import annotations

import httpx
import pytest

from app.upstage import embed as embed_module
from app.upstage.embed import EMBED_BATCH_SIZE, EMBED_MODEL, embed_batch
from app.upstage.errors import UpstageSchemaMismatch


async def test_embed_batch_returns_vectors(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "data": [
                    {"index": 0, "embedding": [0.1] * 4096},
                    {"index": 1, "embedding": [0.2] * 4096},
                ],
                "usage": {"prompt_tokens": 20},
            },
        )

    monkeypatch.setattr(embed_module, "_transport", httpx.MockTransport(handler))
    vectors = await embed_batch(["텍스트 A", "텍스트 B"])
    assert len(vectors) == 2
    assert vectors[0][0] == pytest.approx(0.1)
    assert vectors[1][0] == pytest.approx(0.2)


async def test_embed_preserves_input_order(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "data": [
                    {"index": 1, "embedding": [0.2] * 4},
                    {"index": 0, "embedding": [0.1] * 4},
                ],
                "usage": {"prompt_tokens": 4},
            },
        )

    monkeypatch.setattr(embed_module, "_transport", httpx.MockTransport(handler))
    vectors = await embed_batch(["A", "B"])
    assert vectors[0][0] == pytest.approx(0.1)
    assert vectors[1][0] == pytest.approx(0.2)


def test_batch_size_constant() -> None:
    assert EMBED_BATCH_SIZE == 100


def test_embed_model_constant_is_single_source() -> None:
    assert isinstance(EMBED_MODEL, str)
    assert len(EMBED_MODEL) > 0


async def test_embed_over_batch_size_raises() -> None:
    with pytest.raises(ValueError):
        await embed_batch(["x"] * (EMBED_BATCH_SIZE + 1))


async def test_embed_missing_data_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"usage": {}})

    monkeypatch.setattr(embed_module, "_transport", httpx.MockTransport(handler))
    with pytest.raises(UpstageSchemaMismatch):
        await embed_batch(["a"])


async def test_embed_retries_on_5xx(monkeypatch: pytest.MonkeyPatch) -> None:
    count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal count
        count += 1
        return httpx.Response(500, text="boom")

    monkeypatch.setattr(embed_module, "_transport", httpx.MockTransport(handler))
    with pytest.raises(httpx.HTTPStatusError):
        await embed_batch(["a"])
    assert count == 2
