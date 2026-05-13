from __future__ import annotations

from pathlib import Path

from app.domain.constants import DIMENSION_META
from app.domain.seed_loader import load_stats

_STAT_JSON = Path("seed/stat.json")


def test_stat_seed_loadable() -> None:
    rows = load_stats(_STAT_JSON)
    assert len(rows) >= 5


def test_year_is_int() -> None:
    rows = load_stats(_STAT_JSON)
    for r in rows:
        assert isinstance(r.year, int)
        assert 2000 <= r.year <= 2030


def test_industry_label_consistent() -> None:
    rows = load_stats(_STAT_JSON)
    industries = {r.industry for r in rows}
    assert all(isinstance(i, str) and len(i) > 0 for i in industries)


def test_dimension_key_in_meta() -> None:
    rows = load_stats(_STAT_JSON)
    for r in rows:
        assert r.dimension_key in DIMENSION_META
