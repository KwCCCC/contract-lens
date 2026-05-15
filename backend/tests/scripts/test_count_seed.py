from __future__ import annotations

from pathlib import Path

from scripts.count_seed import count_seed


def test_count_seed_returns_expected_keys() -> None:
    seeds_dir = Path("seed")
    result = count_seed(seeds_dir)

    assert "precedents" in result
    assert "stats" in result
    assert "standards" in result

    assert "total" in result["precedents"]
    assert "by_dimension" in result["precedents"]

    assert "total" in result["stats"]
    assert "by_dimension" in result["stats"]
    assert "by_industry_year" in result["stats"]

    assert "total" in result["standards"]
    assert "by_contract_type" in result["standards"]


def test_count_seed_matches_current_files() -> None:
    seeds_dir = Path("seed")
    result = count_seed(seeds_dir)

    assert result["precedents"]["total"] >= 55
    assert result["stats"]["total"] >= 14
    assert result["standards"]["total"] >= 18
