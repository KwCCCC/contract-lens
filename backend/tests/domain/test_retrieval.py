from __future__ import annotations

from app.domain.retrieval import _post_precedents, _post_standards, _post_stats


def test_post_standards_base_id_dedup() -> None:
    raw = [
        {
            "id": "s-1#wage",
            "metadata": {
                "base_id": "b-1",
                "dimension_key": "wage_weekly_rest",
                "title": "t1",
            },
            "distance": 0.1,
        },
        {
            "id": "s-1#overtime",
            "metadata": {
                "base_id": "b-1",
                "dimension_key": "overtime_premium",
                "title": "t1",
            },
            "distance": 0.15,
        },
        {
            "id": "s-2#wage",
            "metadata": {
                "base_id": "b-2",
                "dimension_key": "wage_weekly_rest",
                "title": "t2",
            },
            "distance": 0.2,
        },
    ]
    out = _post_standards(raw, dimension_filter="wage_weekly_rest")
    base_ids = [r["metadata"]["base_id"] for r in out]
    assert len(base_ids) == len(set(base_ids))
    assert "b-1" in base_ids
    assert "b-2" in base_ids


def test_post_standards_dimension_filter() -> None:
    raw = [
        {
            "id": "s-1#wage",
            "metadata": {"base_id": "b-1", "dimension_key": "wage_weekly_rest"},
            "distance": 0.1,
        },
        {
            "id": "s-1#overtime",
            "metadata": {"base_id": "b-1", "dimension_key": "overtime_premium"},
            "distance": 0.05,
        },
    ]
    out = _post_standards(raw, dimension_filter="wage_weekly_rest")
    assert all(r["metadata"]["dimension_key"] == "wage_weekly_rest" for r in out)


def test_post_precedents_returns_top_1() -> None:
    raw = [
        {
            "id": "c-1",
            "metadata": {"court": "대법원", "decided_at": "2022-01-01"},
            "distance": 0.1,
        },
        {
            "id": "c-2",
            "metadata": {"court": "서울고법", "decided_at": "2020-01-01"},
            "distance": 0.2,
        },
    ]
    out = _post_precedents(raw)
    assert len(out) == 1
    assert out[0]["id"] == "c-1"
    assert out[0]["metadata"]["court"] == "대법원"


def test_post_stats_year_desc() -> None:
    raw = [
        {"id": "st-1", "metadata": {"year": 2022, "industry": "제조"}, "distance": 0.2},
        {"id": "st-2", "metadata": {"year": 2024, "industry": "제조"}, "distance": 0.3},
        {"id": "st-3", "metadata": {"year": 2023, "industry": "제조"}, "distance": 0.1},
    ]
    out = _post_stats(raw)
    years = [r["metadata"]["year"] for r in out]
    assert years == sorted(years, reverse=True)


def test_post_standards_empty_input() -> None:
    assert _post_standards([], dimension_filter="wage_weekly_rest") == []


def test_post_precedents_empty_input() -> None:
    assert _post_precedents([]) == []


def test_post_stats_empty_input() -> None:
    assert _post_stats([]) == []
