import pytest
from pydantic import ValidationError

from app.services.multiagent.schemas import AnalyzerBOut, CaseLawCite


def test_analyzer_b_out_requires_two_rationales() -> None:
    out = AnalyzerBOut(
        sample_size=10,
        sample_match_pct=11.8,
        cited_cases=[CaseLawCite(case_no="2024다123", relevance="해고예고 면제 무효")],
        stat_rationale="시장의 11.8% 만 즉시 해지 약정. 시장 분포 하위 군.",
        precedent_rationale="대법원 2024다123 은 해고예고 면제 약정을 무효로 판시.",
    )
    assert out.stat_rationale.startswith("시장")
    assert out.precedent_rationale.startswith("대법원")


def test_analyzer_b_out_rejects_legacy_rationale_field() -> None:
    with pytest.raises(ValidationError):
        AnalyzerBOut(
            sample_size=10,
            sample_match_pct=11.8,
            cited_cases=[],
            rationale="legacy 단일 필드",  # type: ignore[call-arg]
        )


def test_analyzer_b_out_requires_both_rationales() -> None:
    with pytest.raises(ValidationError):
        AnalyzerBOut(  # type: ignore[call-arg]
            sample_size=10,
            sample_match_pct=11.8,
            cited_cases=[],
            stat_rationale="only stat",
        )


def test_analyzer_b_out_empty_cited_cases_default() -> None:
    out = AnalyzerBOut(
        sample_size=0,
        sample_match_pct=0.0,
        stat_rationale="통계 자료 부족",
        precedent_rationale="관련 판례 없음",
    )
    assert out.cited_cases == []
