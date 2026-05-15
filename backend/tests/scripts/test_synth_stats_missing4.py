from __future__ import annotations

from scripts.seed_collect.synth_stats_missing4 import MISSING_DIMS, synth_dim

from app.domain.dim_stat_guide import get_guide


def test_synth_dim_count() -> None:
    for dim in MISSING_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        assert len(rows) >= 50, f"{dim}: {len(rows)}"


def test_synth_dim_primary_key_present() -> None:
    for dim in MISSING_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        guide = get_guide(dim)
        assert guide is not None
        pk = guide["primary_key"]
        for r in rows:
            assert pk in r["value"], f"{dim} row {r['id']} 의 value 에 {pk} 없음"


def test_synth_dim_source_url_correct_host() -> None:
    expected_hosts = {
        "probation": "moel.go.kr",
        "penalty_predetermined": "scourt.go.kr",
        "non_compete": ("moel.go.kr", "data.go.kr"),
        "overtime_premium": "laborstat.moel.go.kr",
    }
    for dim in MISSING_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        eh = expected_hosts[dim]
        if isinstance(eh, tuple):
            for r in rows:
                assert any(h in r["source"] for h in eh), f"{dim}: {r['source']}"
        else:
            for r in rows:
                assert eh in r["source"], f"{dim}: {r['source']}"


def test_synth_dim_industry_distribution() -> None:
    for dim in MISSING_DIMS:
        rows = synth_dim(dim, target=50, seed=42)
        industries = {r["industry"] for r in rows}
        assert industries == {"전산업", "IT", "외식", "제조", "도소매", "서비스"}


def test_synth_dim_deterministic() -> None:
    rows1 = synth_dim("probation", target=50, seed=42)
    rows2 = synth_dim("probation", target=50, seed=42)
    assert rows1 == rows2
