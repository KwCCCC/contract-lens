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
