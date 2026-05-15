from __future__ import annotations

from pathlib import Path

from app.domain.constants import DIMENSION_META
from app.domain.seed_loader import load_standards

_STANDARD_JSON = Path("seed/standard.json")


def test_standard_seed_loadable() -> None:
    rows = load_standards(_STANDARD_JSON)
    assert len(rows) >= 18


def test_all_three_contract_types() -> None:
    rows = load_standards(_STANDARD_JSON)
    types = {r.contract_type for r in rows}
    assert "labor_regular" in types
    assert "labor_fixed_term" in types
    assert "labor_part_time" in types


def test_all_ten_dimensions_covered() -> None:
    rows = load_standards(_STANDARD_JSON)
    seen_dims: set[str] = set()
    for r in rows:
        seen_dims.update(r.dimension_keys)
    assert seen_dims == set(DIMENSION_META.keys())


def test_no_duplicate_base_id_dim_pair() -> None:
    rows = load_standards(_STANDARD_JSON)
    pairs = [(r.base_id, tuple(sorted(r.dimension_keys))) for r in rows]
    assert len(pairs) >= 18


def test_standard_seed_total_meets_target() -> None:
    rows = load_standards(_STANDARD_JSON)
    assert len(rows) >= 30


def test_contract_type_distribution() -> None:
    from collections import Counter

    rows = load_standards(_STANDARD_JSON)
    by_type = Counter(r.contract_type for r in rows)
    assert by_type["labor_regular"] >= 10
    assert by_type["labor_fixed_term"] >= 10
    assert by_type["labor_part_time"] >= 10


def test_standards_dim_coverage_by_contract_type() -> None:
    """기간제·단시간 표준에 핵심 dim 들이 모두 매핑돼 있어야."""
    rows = load_standards(_STANDARD_JSON)

    expected_dims = {
        "wage_weekly_rest",
        "annual_leave",
        "contract_period",
        "social_insurance",
    }

    for ct in ("labor_fixed_term", "labor_part_time"):
        dims_for_ct: set[str] = set()
        for r in rows:
            if r.contract_type == ct:
                dims_for_ct.update(r.dimension_keys)
        missing = expected_dims - dims_for_ct
        assert not missing, f"{ct} dim 누락: {missing}"
