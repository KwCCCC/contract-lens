from app.domain.dim_distribution import (
    DIM_DISTRIBUTION_RULES,
    get_distribution_rule,
)

EXPECTED_DIMS = {
    "wage_weekly_rest", "annual_leave", "contract_period",
    "social_insurance", "severance_pay", "dismissal",
    "probation", "penalty_predetermined", "non_compete", "overtime_premium",
}


def test_all_10_dims_present() -> None:
    assert set(DIM_DISTRIBUTION_RULES.keys()) == EXPECTED_DIMS


def test_each_dim_has_three_buckets_all_severities() -> None:
    for dim, rule in DIM_DISTRIBUTION_RULES.items():
        assert len(rule["buckets"]) == 3, dim
        severities = {b["severity"] for b in rule["buckets"]}
        assert severities == {"green", "amber", "red"}, dim


def test_bucket_value_pct_sums_to_100() -> None:
    for dim, rule in DIM_DISTRIBUTION_RULES.items():
        total = sum(b["value_pct"] for b in rule["buckets"])
        assert abs(total - 100.0) < 0.5, f"{dim}: total={total}"


def test_each_dim_has_meta_note() -> None:
    for dim, rule in DIM_DISTRIBUTION_RULES.items():
        assert rule["meta_note"]
        assert len(rule["meta_note"]) > 5, dim


def test_get_distribution_rule_known() -> None:
    r = get_distribution_rule("dismissal")
    assert r is not None
    labels = [b["label"] for b in r["buckets"]]
    assert "30일 예고 명시" in labels


def test_get_distribution_rule_unknown() -> None:
    assert get_distribution_rule("nonexistent_dim") is None
