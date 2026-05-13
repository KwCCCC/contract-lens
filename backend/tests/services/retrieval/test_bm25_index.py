from __future__ import annotations

import pytest

from app.domain.seed_schemas import CaseSeed, StandardSeed, StatSeed
from app.services.retrieval.bm25_index import Bm25Indexes, build_bm25_indexes


@pytest.fixture
def _standards() -> list[StandardSeed]:
    return [
        StandardSeed(
            id="s-1",
            base_id="b-1",
            contract_type="labor_regular",
            dimension_keys=["wage_weekly_rest", "overtime_premium"],
            title="임금",
            text="월 200만원",
            source="https://www.law.go.kr/x",
        ),
        StandardSeed(
            id="s-2",
            base_id="b-2",
            contract_type="labor_regular",
            dimension_keys=["dismissal"],
            title="해고",
            text="30일 전 예고",
            source="https://www.law.go.kr/y",
        ),
    ]


@pytest.fixture
def _precedents() -> list[CaseSeed]:
    from datetime import date

    return [
        CaseSeed(
            id="c-1",
            dimension_key="dismissal",
            court="대법원",
            decided_at=date(2022, 1, 1),
            case_no="2022다1",
            summary="해고 예고 의무",
            source="https://www.law.go.kr/c1",
        )
    ]


@pytest.fixture
def _stats() -> list[StatSeed]:
    return [
        StatSeed(
            id="st-1",
            dimension_key="wage_weekly_rest",
            industry="제조",
            year=2024,
            value={"unit": "만원", "median": 280},
            source="https://kostat.go.kr/s1",
        )
    ]


def test_build_indexes_all_three_collections(
    monkeypatch: pytest.MonkeyPatch,
    _standards: list[StandardSeed],
    _precedents: list[CaseSeed],
    _stats: list[StatSeed],
) -> None:
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_standards", lambda: _standards
    )
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_precedents", lambda: _precedents
    )
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_stats", lambda: _stats
    )

    idx = build_bm25_indexes()
    assert isinstance(idx, Bm25Indexes)
    assert idx.standards is not None
    assert idx.precedents is not None
    assert idx.stats is not None
    assert idx.standards_ids == ["b-1", "b-2"]
    assert idx.precedents_ids == ["c-1"]
    assert idx.stats_ids == ["st-1"]


def test_standards_base_to_chroma_expands_per_dimension(
    monkeypatch: pytest.MonkeyPatch,
    _standards: list[StandardSeed],
    _precedents: list[CaseSeed],
    _stats: list[StatSeed],
) -> None:
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_standards", lambda: _standards
    )
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_precedents", lambda: _precedents
    )
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_stats", lambda: _stats
    )

    idx = build_bm25_indexes()
    assert idx.standards_base_to_chroma["b-1"] == [
        "b-1__wage_weekly_rest",
        "b-1__overtime_premium",
    ]
    assert idx.standards_base_to_chroma["b-2"] == ["b-2__dismissal"]


def test_fail_fast_on_empty_standards(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_standards", lambda: []
    )
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_precedents", lambda: []
    )
    monkeypatch.setattr(
        "app.services.retrieval.bm25_index._load_stats", lambda: []
    )
    with pytest.raises(RuntimeError, match="no standard"):
        build_bm25_indexes()
