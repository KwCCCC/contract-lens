from __future__ import annotations

from app.domain.indexer import _format_stat_document_text
from app.domain.seed_schemas import StatSeed


def test_doc_text_contains_primary_key_label_and_value() -> None:
    row = StatSeed(
        id="stat-fixed_term_ratio-2024",
        dimension_key="contract_period",
        industry="전산업",
        year=2024,
        value={"total_workers": 15979175, "fixed_term_workers": 1878085, "fixed_term_ratio_pct": 11.8},
        source="https://example.go.kr/x",
    )
    text = _format_stat_document_text(row)
    assert "contract_period" in text
    assert "기간제 근로자 비율" in text
    assert "11.8" in text
    assert "%" in text


def test_doc_text_fallback_when_primary_key_missing() -> None:
    row = StatSeed(
        id="stat-x-2024",
        dimension_key="contract_period",
        industry="전산업",
        year=2024,
        value={"total_workers": 15979175},
        source="https://example.go.kr/x",
    )
    text = _format_stat_document_text(row)
    assert "통계 자료 부족" in text or "primary_key 없음" in text


def test_doc_text_unknown_dim_falls_back_to_legacy_format() -> None:
    # validation bypass: unknown_dim 은 DIMENSION_META 에 없어서 Pydantic reject 됨
    row = StatSeed.model_construct(
        id="stat-unknown-2024",
        dimension_key="unknown_dim",
        industry="전산업",
        year=2024,
        value={"x": 1},
        source="https://example.go.kr/x",
    )
    text = _format_stat_document_text(row)
    assert "unknown_dim" in text
