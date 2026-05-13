from __future__ import annotations

import pytest

from app.services.retrieval import (
    CollectionHit,
    RetrievedHits,
    _expand_standards_bm25,
    _post_precedents,
    _post_standards,
    _post_stats,
    _rrf_combine,
    _select_priority_dimensions,
)


def test_rrf_combine_rank_based() -> None:
    dense = ["b", "a", "d"]
    bm25 = ["a", "b", "c"]
    result = _rrf_combine(dense, bm25, k=60)
    ids = [doc_id for doc_id, _ in result]
    # a, b 가 양쪽 상위 → 최상위
    assert ids[0] in ("a", "b")
    assert ids[1] in ("a", "b")
    assert ids[0] != ids[1]
    # c, d 는 한쪽에만
    assert "c" in ids and "d" in ids


def test_rrf_combine_score_formula() -> None:
    dense = ["x"]
    bm25 = ["x"]
    result = _rrf_combine(dense, bm25, k=60)
    # 동일 id 가 양쪽 rank 1 → 1/(60+1) + 1/(60+1)
    assert result[0][0] == "x"
    assert result[0][1] == pytest.approx(2.0 / 61)


def test_rrf_combine_empty_returns_empty() -> None:
    assert _rrf_combine([], [], k=60) == []


def test_select_priority_dimensions_risk_critical_first() -> None:
    selected = _select_priority_dimensions(
        ["wage_weekly_rest", "dismissal", "contract_period"]
    )
    # dismissal 만 risk_critical → 그것만 선택
    assert selected == ["dismissal"]


def test_select_priority_dimensions_multiple_risk_critical() -> None:
    selected = _select_priority_dimensions(["dismissal", "non_compete", "annual_leave"])
    assert set(selected) == {"dismissal", "non_compete"}
    assert "annual_leave" not in selected


def test_select_priority_dimensions_single_pass_through() -> None:
    assert _select_priority_dimensions(["wage_weekly_rest"]) == ["wage_weekly_rest"]


def test_select_priority_dimensions_all_normal_returns_all() -> None:
    selected = _select_priority_dimensions(["wage_weekly_rest", "annual_leave"])
    assert selected == ["wage_weekly_rest", "annual_leave"]


def test_expand_standards_bm25_expands_base_to_chroma() -> None:
    bm25_top = [("b-1", 0.7), ("b-2", 0.3)]
    base_to_chroma = {
        "b-1": ["b-1__wage_weekly_rest", "b-1__overtime_premium"],
        "b-2": ["b-2__dismissal"],
    }
    expanded = _expand_standards_bm25(bm25_top, base_to_chroma)
    ids = [cid for cid, _ in expanded]
    assert ids == [
        "b-1__wage_weekly_rest",
        "b-1__overtime_premium",
        "b-2__dismissal",
    ]


def test_expand_standards_bm25_missing_base_skipped() -> None:
    bm25_top = [("b-missing", 0.5)]
    expanded = _expand_standards_bm25(bm25_top, {})
    assert expanded == []


def _meta(base_id: str, dim: str) -> dict[str, str]:
    return {"base_id": base_id, "dimension_key": dim}


def test_post_standards_filters_by_priority_dim_and_dedups_base() -> None:
    rrf = [
        ("b-1__wage_weekly_rest", 0.8),
        ("b-1__overtime_premium", 0.7),  # 같은 base, 다른 dim
        ("b-2__wage_weekly_rest", 0.5),
    ]
    metas = {
        "b-1__wage_weekly_rest": _meta("b-1", "wage_weekly_rest"),
        "b-1__overtime_premium": _meta("b-1", "overtime_premium"),
        "b-2__wage_weekly_rest": _meta("b-2", "wage_weekly_rest"),
    }
    docs = {cid: "doc" for cid in metas}
    hit = _post_standards(rrf, ["wage_weekly_rest"], metas, docs)
    assert hit is not None
    assert hit.base_id == "b-1"
    assert hit.chroma_id == "b-1__wage_weekly_rest"


def test_post_standards_returns_none_when_no_dim_match() -> None:
    rrf = [("b-1__overtime_premium", 0.7)]
    metas = {"b-1__overtime_premium": _meta("b-1", "overtime_premium")}
    docs = {"b-1__overtime_premium": "d"}
    assert _post_standards(rrf, ["wage_weekly_rest"], metas, docs) is None


def test_post_standards_risk_critical_priority() -> None:
    rrf = [
        ("b-1__wage_weekly_rest", 0.9),  # normal 매칭 1위
        ("b-2__dismissal", 0.5),  # risk-critical
    ]
    metas = {
        "b-1__wage_weekly_rest": _meta("b-1", "wage_weekly_rest"),
        "b-2__dismissal": _meta("b-2", "dismissal"),
    }
    docs = {cid: "d" for cid in metas}
    hit = _post_standards(rrf, ["wage_weekly_rest", "dismissal"], metas, docs)
    assert hit is not None
    assert hit.base_id == "b-2"  # risk-critical 우선


def test_post_precedents_top1_with_dim_filter() -> None:
    rrf = [
        ("c-1", 0.9),
        ("c-2", 0.7),
    ]
    metas = {
        "c-1": {"id": "c-1", "dimension_key": "overtime_premium"},  # filter 탈락
        "c-2": {"id": "c-2", "dimension_key": "dismissal"},
    }
    docs = {"c-1": "a", "c-2": "b"}
    hit = _post_precedents(rrf, ["dismissal"], metas, docs)
    assert hit is not None
    assert hit.base_id == "c-2"
    assert hit.chroma_id == "c-2"


def test_post_precedents_returns_none_when_no_match() -> None:
    rrf = [("c-1", 0.9)]
    metas = {"c-1": {"id": "c-1", "dimension_key": "overtime_premium"}}
    docs = {"c-1": "a"}
    assert _post_precedents(rrf, ["dismissal"], metas, docs) is None


def test_post_stats_sorts_year_desc_within_dim_filter() -> None:
    rrf = [
        ("st-old", 0.9),
        ("st-new", 0.5),
        ("st-other", 0.7),
    ]
    metas = {
        "st-old": {"id": "st-old", "dimension_key": "wage_weekly_rest", "year": 2020},
        "st-new": {"id": "st-new", "dimension_key": "wage_weekly_rest", "year": 2024},
        "st-other": {"id": "st-other", "dimension_key": "annual_leave", "year": 2025},
    }
    docs = {cid: "d" for cid in metas}
    hit = _post_stats(rrf, ["wage_weekly_rest"], metas, docs)
    assert hit is not None
    assert hit.base_id == "st-new"  # year desc → 2024 가 먼저


def test_collection_hit_and_retrieved_hits_are_dataclasses() -> None:
    h = CollectionHit(base_id="b", chroma_id="b__d", metadata={"k": "v"}, document_text="d")
    assert h.base_id == "b"
    r = RetrievedHits(standard=h, precedent=None, stat=None)
    assert r.standard is h
    assert r.precedent is None


def test_post_stats_returns_none_when_no_dim_match() -> None:
    rrf = [("st-x", 0.9)]
    metas = {"st-x": {"id": "st-x", "dimension_key": "annual_leave", "year": 2024}}
    docs = {"st-x": "d"}
    assert _post_stats(rrf, ["wage_weekly_rest"], metas, docs) is None
