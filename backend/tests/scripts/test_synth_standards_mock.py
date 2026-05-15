from __future__ import annotations

from scripts.seed_collect.synth_standards_mock import (
    CONTRACT_TYPES,
    TARGETS,
    synth_contract_type,
)


def test_synth_meets_target_per_type():
    for ct in CONTRACT_TYPES:
        rows = synth_contract_type(ct, count=TARGETS[ct], seed=42)
        assert len(rows) == TARGETS[ct], f"{ct}: {len(rows)}"


def test_synth_row_required_fields():
    rows = synth_contract_type("labor_minor", count=15, seed=42)
    for r in rows:
        for f in ["id", "contract_type", "dimension_key", "base_id", "title", "text", "source"]:
            assert f in r, f"{r['id']}: missing {f}"
        assert r["contract_type"] == "labor_minor"


def test_synth_base_id_mock_infix():
    rows = synth_contract_type("labor_simple_labor", count=15, seed=42)
    for r in rows:
        assert "-mock-" in r["base_id"]


def test_synth_source_go_kr():
    rows = synth_contract_type("labor_regular", count=5, seed=42)
    for r in rows:
        assert ".go.kr" in r["source"] or ".or.kr" in r["source"]


def test_synth_deterministic():
    a = synth_contract_type("labor_construction_daily", count=8, seed=42)
    b = synth_contract_type("labor_construction_daily", count=8, seed=42)
    assert a == b
