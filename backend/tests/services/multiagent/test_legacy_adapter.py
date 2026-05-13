from app.services.multiagent.legacy_adapter import to_legacy_output
from app.services.multiagent.schemas import AnalyzerAOut, AnalyzerBOut, CaseLawCite, JudgeOut


def test_adapter_returns_solar_comparison_output_dict():
    a = AnalyzerAOut(standard_ref="§6 ②", standard_quote="1주 12시간 한도", diff="누락", rationale="r")
    b = AnalyzerBOut(sample_size=100, sample_match_pct=20.0,
                     cited_cases=[CaseLawCite(case_no="2024나1", relevance="다툼")], rationale="r")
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
