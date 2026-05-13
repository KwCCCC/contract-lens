from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import chromadb
import pytest

from app.domain.indexer import (
    index_precedents_to_chroma,
    index_standards_to_chroma,
    index_stats_to_chroma,
)
from app.domain.seed_schemas import CaseSeed, StandardSeed, StatSeed


@pytest.fixture
def chroma_client(tmp_path: Path) -> Iterator[chromadb.api.ClientAPI]:
    client = chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    yield client


@pytest.mark.asyncio
async def test_standard_row_replicates_per_dimension(
    chroma_client: chromadb.api.ClientAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    row = StandardSeed(
        id="s-1",
        base_id="base-1",
        contract_type="labor_regular",
        dimension_keys=["wage_weekly_rest", "overtime_premium"],
        title="t",
        text="임금 200만원",
        source="https://www.law.go.kr/x",
    )

    async def fake_embed(texts: list[str]) -> list[list[float]]:
        return [[0.1] * 4 for _ in texts]

    monkeypatch.setattr("app.domain.indexer.embed_batch", fake_embed)
    await index_standards_to_chroma(chroma_client, [row])
    col = chroma_client.get_collection("standards")
    assert col.count() == 2


@pytest.mark.asyncio
async def test_base_id_metadata_carried(
    chroma_client: chromadb.api.ClientAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    row = StandardSeed(
        id="s-1",
        base_id="base-99",
        contract_type="labor_regular",
        dimension_keys=["wage_weekly_rest"],
        title="t",
        text="x",
        source="https://www.law.go.kr/x",
    )

    async def fake_embed(texts: list[str]) -> list[list[float]]:
        return [[0.1] * 4 for _ in texts]

    monkeypatch.setattr("app.domain.indexer.embed_batch", fake_embed)
    await index_standards_to_chroma(chroma_client, [row])
    col = chroma_client.get_collection("standards")
    result: dict[str, Any] = col.get(include=["metadatas", "embeddings"])
    metadatas = result["metadatas"]
    embeddings = result["embeddings"]
    assert metadatas is not None and len(metadatas) == 1
    assert metadatas[0]["base_id"] == "base-99"
    assert embeddings is not None and len(embeddings) == 1
    assert [float(x) for x in embeddings[0]] == pytest.approx([0.1] * 4)


@pytest.mark.asyncio
async def test_precedents_indexed(
    chroma_client: chromadb.api.ClientAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    row = CaseSeed(
        id="c-1",
        dimension_key="penalty_predetermined",
        court="대법",
        decided_at="2020-01-01",  # type: ignore[arg-type]
        case_no="1",
        summary="요지",
        source="https://www.law.go.kr/x",
    )

    async def fake_embed(texts: list[str]) -> list[list[float]]:
        return [[0.1] * 4 for _ in texts]

    monkeypatch.setattr("app.domain.indexer.embed_batch", fake_embed)
    await index_precedents_to_chroma(chroma_client, [row])
    col = chroma_client.get_collection("precedents")
    assert col.count() == 1


@pytest.mark.asyncio
async def test_stats_indexed(
    chroma_client: chromadb.api.ClientAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    row = StatSeed(
        id="st-1",
        dimension_key="probation",
        industry="제조",
        year=2024,
        value={"avg": 90},
        source="https://kosis.go.kr/x",
    )

    async def fake_embed(texts: list[str]) -> list[list[float]]:
        return [[0.1] * 4 for _ in texts]

    monkeypatch.setattr("app.domain.indexer.embed_batch", fake_embed)
    await index_stats_to_chroma(chroma_client, [row])
    col = chroma_client.get_collection("stats")
    assert col.count() == 1
