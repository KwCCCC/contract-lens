from app.domain.dim_stat_guide import DIM_STAT_GUIDE, get_guide

EXPECTED_DIMS = {
    "wage_weekly_rest", "annual_leave", "contract_period",
    "social_insurance", "severance_pay", "dismissal",
    "probation", "penalty_predetermined", "non_compete", "overtime_premium",
}

EXPECTED_NARRATIVE_TYPES = {"distribution", "prevalence", "risk"}


def test_dim_stat_guide_covers_all_10_dims() -> None:
    assert set(DIM_STAT_GUIDE.keys()) == EXPECTED_DIMS


def test_each_entry_has_required_fields() -> None:
    for dim, entry in DIM_STAT_GUIDE.items():
        assert "primary_key" in entry, dim
        assert "label" in entry, dim
        assert "unit" in entry, dim
        assert "narrative_type" in entry, dim
        assert entry["narrative_type"] in EXPECTED_NARRATIVE_TYPES, dim


def test_get_guide_returns_entry() -> None:
    g = get_guide("probation")
    assert g is not None
    assert g["primary_key"] == "median_days"
    assert g["narrative_type"] == "distribution"


def test_get_guide_unknown_dim_returns_none() -> None:
    assert get_guide("nonexistent_dim") is None


def test_specific_dim_mappings() -> None:
    assert DIM_STAT_GUIDE["wage_weekly_rest"]["primary_key"] == "hourly_krw"
    assert DIM_STAT_GUIDE["penalty_predetermined"]["narrative_type"] == "risk"
    assert DIM_STAT_GUIDE["non_compete"]["narrative_type"] == "prevalence"
    assert DIM_STAT_GUIDE["overtime_premium"]["unit"] == "원"
