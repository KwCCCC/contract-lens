from __future__ import annotations

from scripts.seed_collect.synth_standards_mock import (
    CONTRACT_TYPES,
    TARGETS,
    synth_contract_type,
)


def test_synth_meets_target_per_type() -> None:
    for ct in CONTRACT_TYPES:
        rows = synth_contract_type(ct, count=TARGETS[ct], seed=42)
        assert len(rows) == TARGETS[ct], f"{ct}: {len(rows)}"


def test_synth_row_required_fields() -> None:
    rows = synth_contract_type("labor_minor", count=15, seed=42)
    for r in rows:
        for f in ["id", "contract_type", "dimension_keys", "base_id", "title", "text", "source"]:
            assert f in r, f"{r['id']}: missing {f}"
        assert "dimension_key" not in r, f"{r['id']}: dimension_key (singular) 필드가 있으면 안 됨"
        assert r["contract_type"] == "labor_minor"


def test_synth_base_id_mock_infix() -> None:
    rows = synth_contract_type("labor_simple_labor", count=15, seed=42)
    for r in rows:
        assert "-mock-" in r["base_id"]


def test_synth_source_go_kr() -> None:
    rows = synth_contract_type("labor_regular", count=5, seed=42)
    for r in rows:
        assert ".go.kr" in r["source"] or ".or.kr" in r["source"]


def test_synth_deterministic() -> None:
    a = synth_contract_type("labor_construction_daily", count=8, seed=42)
    b = synth_contract_type("labor_construction_daily", count=8, seed=42)
    assert a == b


def test_synth_rows_pass_pydantic_validation() -> None:
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../backend/src"))
    from app.domain.seed_schemas import StandardSeed
    for ct in CONTRACT_TYPES:
        rows = synth_contract_type(ct, count=TARGETS[ct], seed=42)
        for r in rows:
            StandardSeed(**r)


def test_synth_text_dimension_consistency() -> None:
    """labor_regular 의 wage_weekly_rest row 가 생성되지 않음을 확인 (pools 에 없음).
    실제 pools 에 있는 dim (non_compete) 의 text 가 경업금지 키워드를 포함하는지 확인."""
    rows = synth_contract_type("labor_regular", count=5, seed=42)
    for r in rows:
        assert "wage_weekly_rest" not in r["dimension_keys"], (
            f"labor_regular 는 wage_weekly_rest pool 이 없으므로 해당 dim 이 나오면 안 됨: {r['id']}"
        )
    # non_compete 또는 penalty_predetermined dim 의 text 가 의미 정합한지 확인
    for r in rows:
        if "non_compete" in r["dimension_keys"]:
            assert any(kw in r["text"] for kw in ["경업", "경업금지", "업계 취업"])
        if "penalty_predetermined" in r["dimension_keys"]:
            assert any(kw in r["text"] for kw in ["위약금", "손해배상", "반환"])
