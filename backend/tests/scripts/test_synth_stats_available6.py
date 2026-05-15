from __future__ import annotations

from scripts.seed_collect.synth_stats_available6 import (
    AVAILABLE_DIMS,
    augment_real_row,
    synth_dim,
)

from app.domain.dim_stat_guide import get_guide


def test_augment_adds_primary_key_when_equivalent_exists() -> None:
    row = {
        "id": "stat-x", "dimension_key": "wage_weekly_rest", "industry": "전산업", "year": 2024,
        "value": {"hourly_minimum_krw": 9860}, "source": "https://x.go.kr",
    }
    augmented = augment_real_row(row)
    assert augmented is not None
    assert augmented["value"]["hourly_krw"] == 9860


def test_augment_keeps_existing_primary_key() -> None:
    row = {
        "id": "stat-y", "dimension_key": "wage_weekly_rest", "industry": "전산업", "year": 2024,
        "value": {"hourly_krw": 10320, "extra": 1}, "source": "https://x.go.kr",
    }
    out = augment_real_row(row)
    assert out is not None
    assert out["value"]["hourly_krw"] == 10320
    assert out["value"]["extra"] == 1


def test_augment_returns_none_when_no_equivalent() -> None:
    row = {
        "id": "stat-z", "dimension_key": "wage_weekly_rest", "industry": "전산업", "year": 2024,
        "value": {"unrelated": 42}, "source": "https://x.go.kr",
    }
    assert augment_real_row(row) is None


def test_synth_dim_count_target_50() -> None:
    for dim in AVAILABLE_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        assert len(rows) >= 50, f"{dim}: {len(rows)}"


def test_synth_dim_primary_key_present() -> None:
    for dim in AVAILABLE_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        guide = get_guide(dim)
        assert guide is not None
        pk = guide["primary_key"]
        for r in rows:
            assert pk in r["value"]
