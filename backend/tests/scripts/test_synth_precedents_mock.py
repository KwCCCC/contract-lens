from __future__ import annotations

from scripts.seed_collect.synth_precedents_mock import (
    DIMS,
    TARGETS,
    synth_dim,
)


def test_synth_dim_meets_target() -> None:
    for dim in DIMS:
        rows = synth_dim(dim, count=TARGETS[dim], seed=42)
        assert len(rows) == TARGETS[dim], f"{dim}: {len(rows)} vs target {TARGETS[dim]}"


def test_synth_row_id_format() -> None:
    rows = synth_dim("non_compete", count=22, seed=42)
    for r in rows:
        assert r["id"].startswith("case_synth_non_compete_")


def test_synth_row_required_fields() -> None:
    rows = synth_dim("dismissal", count=7, seed=42)
    for r in rows:
        for f in ["id", "dimension_key", "court", "decided_at", "case_no", "summary", "source"]:
            assert f in r, f"{r['id']}: missing {f}"


def test_synth_row_source_url_law_go_kr() -> None:
    rows = synth_dim("annual_leave", count=19, seed=42)
    for r in rows:
        assert "law.go.kr/LSW/precInfoP.do" in r["source"]


def test_synth_dim_deterministic() -> None:
    a = synth_dim("probation", count=8, seed=42)
    b = synth_dim("probation", count=8, seed=42)
    assert a == b
