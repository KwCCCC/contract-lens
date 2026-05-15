from __future__ import annotations

from pathlib import Path

from app.domain.constants import DIMENSION_META
from app.domain.seed_loader import load_stats

_STAT_JSON = Path("seed/stat.json")


def test_stat_seed_loadable() -> None:
    rows = load_stats(_STAT_JSON)
    assert len(rows) >= 84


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


def test_dim_distribution_meets_targets() -> None:
    rows = load_stats(_STAT_JSON)
    from collections import Counter

    by_dim = Counter(r.dimension_key for r in rows)
    for dim in DIMENSION_META:
        assert by_dim[dim] >= 7, f"{dim} 통계 부족: {by_dim[dim]}"

    assert by_dim["penalty_predetermined"] >= 9
    assert by_dim["non_compete"] >= 8
    assert by_dim["overtime_premium"] >= 9


def test_synth_stats_use_allowed_industries() -> None:
    rows = load_stats(_STAT_JSON)
    synth = [r for r in rows if "synth" in r.id]
    assert len(synth) >= 70
    allowed = {"전산업", "IT", "외식", "제조", "도소매", "서비스"}
    for r in synth:
        assert r.industry in allowed, f"비허용 industry: {r.id} → {r.industry}"


def test_synth_stats_year_range() -> None:
    rows = load_stats(_STAT_JSON)
    synth = [r for r in rows if r.id.startswith("stat-synth-")]
    for r in synth:
        assert 2022 <= r.year <= 2025


def test_synth_stats_value_pattern_keys() -> None:
    """spec §5.3 의 7 패턴 키 셋 중 하나(또는 부분집합)에 합치해야 함."""
    rows = load_stats(_STAT_JSON)
    synth = [r for r in rows if r.id.startswith("stat-synth-")]

    pattern_keys = {
        frozenset({"hourly_krw", "monthly_209hr_krw", "yoy_change_pct"}),
        frozenset({"hourly_krw", "monthly_209hr_krw", "increase_pct"}),
        frozenset({"hourly_krw", "monthly_209hr_krw"}),
        frozenset({"total_subscribers_thousands", "coverage_pct"}),
        frozenset({"incident_rate_pct", "n_workers", "total_cases"}),
        frozenset({"incident_rate_pct", "n_workers"}),
        frozenset({"avg_days", "median_days", "p25_days", "p75_days"}),
        frozenset({"avg_days", "median_days", "p25_days", "p75_days", "max_days_legal"}),
        frozenset({"avg_days", "median_days"}),
        frozenset({"avg_days", "avg_used_days", "median_days"}),
        frozenset({"avg_days", "avg_used_days", "median_days", "p25_days", "p75_days"}),
        frozenset({"autonomy_pct", "avg_used_days"}),
        frozenset({"median_krw", "p25_krw", "p75_krw", "sample_size"}),
        frozenset({"median_krw", "p25_krw", "p75_krw"}),
        frozenset({"agreement_pct", "dispute_pct", "nullified_pct"}),
        frozenset({"agreement_pct", "dispute_pct"}),
        frozenset({"total_cases", "resolution_rate_pct", "avg_resolution_days"}),
        frozenset({"total_cases", "resolution_rate_pct"}),
        frozenset({"nullified_pct", "resolution_rate_pct", "total_cases"}),
        frozenset({"nullified_pct", "total_cases", "avg_resolution_days"}),
        frozenset({"fixed_term_ratio_pct", "written_contract_rate_pct"}),
        frozenset({"fixed_term_ratio_pct", "total_workers"}),
        frozenset({"regional_thousands", "total_thousands", "workplace_general_thousands"}),
        frozenset({"workplace_general_thousands", "regional_thousands"}),
        frozenset({"total_assets_trillion_krw", "yoy_change_pct"}),
        frozenset({"total_assets_trillion_krw", "share_of_private_pension_pct"}),
        frozenset({"affected_workers", "resolution_rate_pct", "total_arrears_100m_krw"}),
        frozenset({"affected_workers", "total_arrears_100m_krw", "resolution_rate_pct", "unresolved_100m_krw", "yoy_change_pct"}),
    }
    union = frozenset().union(*pattern_keys)
    for r in synth:
        keys = frozenset(r.value.keys())
        assert keys in pattern_keys or keys.issubset(
            union
        ), f"비표준 value 키 셋: {r.id} → {sorted(keys)}"


def test_synth_stats_no_id_collision() -> None:
    rows = load_stats(_STAT_JSON)
    all_ids = [r.id for r in rows]
    assert len(set(all_ids)) == len(all_ids)


def test_synth_stats_source_url_domains() -> None:
    rows = load_stats(_STAT_JSON)
    synth = [r for r in rows if r.id.startswith("stat-synth-")]
    allowed_hosts = (
        "moel.go.kr",
        "nhis.or.kr",
        "nps.or.kr",
        "comwel.or.kr",
        "labor.moel.go.kr",
    )
    for r in synth:
        assert any(h in r.source for h in allowed_hosts), f"비허용 도메인: {r.source}"
