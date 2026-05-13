from __future__ import annotations

from datetime import date
from pathlib import Path

from app.domain.seed_loader import load_cases

_CASE_JSON = Path("seed/precedents.json")


def test_case_seed_loadable() -> None:
    rows = load_cases(_CASE_JSON)
    assert len(rows) >= 10


def test_risk_critical_dimensions_present() -> None:
    rows = load_cases(_CASE_JSON)
    dims = {r.dimension_key for r in rows}
    assert "penalty_predetermined" in dims
    assert "dismissal" in dims
    assert "non_compete" in dims


def test_decided_at_is_date() -> None:
    rows = load_cases(_CASE_JSON)
    for r in rows:
        assert isinstance(r.decided_at, date)
