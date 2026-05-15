from app.services.multiagent.legacy_adapter import to_legacy_output
from app.services.multiagent.schemas import (
    AnalyzerAOut,
    AnalyzerBOut,
    CaseLawCite,
    Highlight,
    JudgeOut,
)


def test_adapter_returns_solar_comparison_output_dict() -> None:
    a = AnalyzerAOut(standard_ref="§6 ②", standard_quote="1주 12시간 한도", diff="누락", rationale="r")
    b = AnalyzerBOut(sample_size=100, sample_match_pct=20.0,
                     cited_cases=[CaseLawCite(case_no="2024나1", relevance="다툼")],
                     stat_rationale="표본 20%, 한도 미기재",
                     precedent_rationale="판례 2024나1: 다툼 확인")
    j = JudgeOut(consensus="agree", severity="amber",
                 summary="표준과 차이 + 실무 20%", recommendation="명시 권장")
    out = to_legacy_output(judge_out=j, a_out=a, b_out=b)
    assert out["severity"] == "amber"
    assert out["summary"].startswith("표준과 차이")
    assert out["comparisons"]["standard"]["relevant"] is True
    assert out["comparisons"]["standard"]["diff_text"] == "누락"
    assert out["comparisons"]["precedent"]["relevant"] is True
    assert "2024나1" in out["comparisons"]["precedent"]["reason"]
    assert out["comparisons"]["stat"]["relevant"] is True
    assert out["highlights"] == []


def test_adapter_carries_judge_highlights() -> None:
    a = AnalyzerAOut(standard_ref="§6", standard_quote="q", diff="d", rationale="r")
    b = AnalyzerBOut(sample_size=10, sample_match_pct=5.0,
                     stat_rationale="표본 5%, 위약금 관련",
                     precedent_rationale="관련 판례 없음")
    j = JudgeOut(
        consensus="agree",
        severity="red",
        summary="s",
        recommendation="r",
        highlights=[Highlight(text_span="위약금 300만원", severity="red", reason="표준 차이")],
    )
    out = to_legacy_output(judge_out=j, a_out=a, b_out=b)
    assert out["highlights"] == [
        {"text_span": "위약금 300만원", "severity": "red", "reason": "표준 차이"}
    ]


def test_judge_highlights_flow_through_to_paragraph_marks() -> None:
    """Judge highlights → SolarComparisonOutput → _locate_marks → Paragraph.marks 비지 않음."""
    from app.services.assemble import _locate_marks
    from app.services.comparison import SolarComparisonOutput

    a = AnalyzerAOut(standard_ref="§6", standard_quote="q", diff="d", rationale="r")
    b = AnalyzerBOut(sample_size=10, sample_match_pct=5.0,
                     stat_rationale="표본 5%, 위약금 관련",
                     precedent_rationale="관련 판례 없음")
    j = JudgeOut(
        consensus="agree",
        severity="red",
        summary="s",
        recommendation="r",
        highlights=[Highlight(text_span="위약금 300만원", severity="red", reason="표준 차이")],
    )
    solar = SolarComparisonOutput.model_validate(to_legacy_output(judge_out=j, a_out=a, b_out=b))
    marks_by_para = _locate_marks(["제5조 위약금 300만원을 지급한다"], solar.highlights)
    assert len(marks_by_para[0]) == 1
    assert marks_by_para[0][0].text_span == "위약금 300만원"
    assert marks_by_para[0][0].severity == "red"
