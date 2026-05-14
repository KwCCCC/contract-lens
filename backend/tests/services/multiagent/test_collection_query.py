from collections.abc import Sequence
from unittest.mock import MagicMock

import pytest

from app.services.multiagent.collection_query import get_by_id, query_collection


@pytest.mark.asyncio
async def test_query_collection_returns_top_k_with_scores(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_embed(texts: Sequence[str]) -> list[list[float]]:
        return [[0.1] * 8 for _ in texts]
    monkeypatch.setattr("app.services.multiagent.collection_query.embed_batch", fake_embed)

    fake_col = MagicMock()
    fake_col.query.return_value = {
        "documents": [["doc1", "doc2"]],
        "metadatas": [[{"id": "a", "dimension_key": "wage_weekly_rest"},
                       {"id": "b", "dimension_key": "wage_weekly_rest"}]],
        "distances": [[0.2, 0.4]],
    }
    out = await query_collection(fake_col, "임금 지급", top_k=2)
    assert len(out) == 2
    assert out[0]["document_text"] == "doc1"
    assert out[0]["metadata"]["id"] == "a"
    assert 0.7 < out[0]["score"] < 0.9


@pytest.mark.asyncio
async def test_query_collection_with_dimension_filter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_embed(texts: Sequence[str]) -> list[list[float]]:
        return [[0.1] * 8 for _ in texts]
    monkeypatch.setattr("app.services.multiagent.collection_query.embed_batch", fake_embed)

    fake_col = MagicMock()
    fake_col.query.return_value = {"documents": [[]], "metadatas": [[]], "distances": [[]]}
    await query_collection(fake_col, "x", top_k=3, dimension_key="overtime_premium")
    call_kwargs = fake_col.query.call_args.kwargs
    assert call_kwargs["where"] == {"dimension_key": "overtime_premium"}


@pytest.mark.asyncio
async def test_query_collection_empty_query() -> None:
    out = await query_collection(MagicMock(), "  ")
    assert out == []


@pytest.mark.asyncio
async def test_get_by_id_returns_document() -> None:
    fake_col = MagicMock()
    fake_col.get.return_value = {
        "documents": ["full text"],
        "metadatas": [{"case_no": "2024나1"}],
    }
    out = await get_by_id(fake_col, "case_616255")
    assert out is not None
    assert out["document_text"] == "full text"


@pytest.mark.asyncio
async def test_get_by_id_missing() -> None:
    fake_col = MagicMock()
    fake_col.get.return_value = {"documents": [], "metadatas": []}
    out = await get_by_id(fake_col, "nope")
    assert out is None
