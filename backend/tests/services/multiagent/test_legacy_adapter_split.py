from app.services.multiagent.legacy_adapter import to_legacy_output
from app.services.multiagent.schemas import (
    AnalyzerAOut,
    AnalyzerBOut,
    CaseLawCite,
    JudgeOut,
)


def _judge():
    return JudgeOut(
        consensus="agree", severity="red",
        summary="요약", recommendation="권고", highlights=[],
    )


def _a():
    return AnalyzerAOut(
        standard_ref="x", standard_quote="y", diff="d", rationale="A rationale",
    )


def _b(*, sample_size=10, cited=None, stat_rationale="시장의 11.8% 만 채택.", precedent_rationale="대법원 2024다123 판시."):
    return AnalyzerBOut(
        sample_size=sample_size,
        sample_match_pct=11.8,
        cited_cases=cited if cited is not None else [CaseLawCite(case_no="2024다123", relevance="해고예고 면제 무효")],
        stat_rationale=stat_rationale,
        precedent_rationale=precedent_rationale,
    )


def test_stat_reason_uses_stat_rationale() -> None:
    out = to_legacy_output(judge_out=_judge(), a_out=_a(), b_out=_b())
    assert out["comparisons"]["stat"]["reason"] == "시장의 11.8% 만 채택."


def test_precedent_reason_includes_cited_cases_prefix_and_precedent_rationale() -> None:
    out = to_legacy_output(judge_out=_judge(), a_out=_a(), b_out=_b())
    assert out["comparisons"]["precedent"]["reason"] == "2024다123 - 대법원 2024다123 판시."


def test_stat_relevant_false_when_sample_size_zero() -> None:
    b = _b(sample_size=0, cited=[], stat_rationale="통계 자료 부족", precedent_rationale="관련 판례 없음")
    out = to_legacy_output(judge_out=_judge(), a_out=_a(), b_out=b)
    assert out["comparisons"]["stat"]["relevant"] is False


def test_precedent_reason_without_cited_falls_back_to_rationale_only() -> None:
    b = _b(cited=[], precedent_rationale="판례 시각 본문")
    out = to_legacy_output(judge_out=_judge(), a_out=_a(), b_out=b)
    assert out["comparisons"]["precedent"]["reason"] == "판례 시각 본문"
    assert out["comparisons"]["precedent"]["relevant"] is False


def test_stat_and_precedent_reasons_differ() -> None:
    out = to_legacy_output(judge_out=_judge(), a_out=_a(), b_out=_b())
    assert out["comparisons"]["stat"]["reason"] != out["comparisons"]["precedent"]["reason"]
