from app.services.multiagent.schemas import (
    AnalyzerAOut,
    AnalyzerBOut,
    CaseLawCite,
    Highlight,
    JudgeOut,
    LawArticle,
    VerifierOut,
)


def test_analyzer_a_out_validates() -> None:
    out = AnalyzerAOut(
        standard_ref="표준 근로계약서 §6 ②",
        standard_quote="근로자 동의 시 1주 12시간 한도",
        diff="한도 누락",
        rationale="표준은 한도 명시. 본 조항은 누락.",
    )
    assert out.diff == "한도 누락"


def test_analyzer_b_out_with_cited_cases() -> None:
    out = AnalyzerBOut(
        sample_size=124,
        sample_match_pct=19.0,
        cited_cases=[CaseLawCite(case_no="2024나2013287", relevance="한도 다툼")],
        stat_rationale="유사 표본 19%, 한도 미기재 비율",
        precedent_rationale="판례 2024나2013287: 한도 다툼 확인",
    )
    assert out.cited_cases[0].case_no == "2024나2013287"


def test_judge_out_severity_literal() -> None:
    out = JudgeOut(
        consensus="agree",
        severity="amber",
        summary="표준과 차이 + 실무 19%",
        recommendation="한도 명시 권장",
    )
    assert out.severity == "amber"


def test_judge_out_highlights_field() -> None:
    out = JudgeOut(
        consensus="agree",
        severity="red",
        summary="위약금 명시로 표준과 차이",
        recommendation="변호사 상담 권장",
        highlights=[
            Highlight(text_span="위약금 300만원", severity="red", reason="표준은 위약금 명시 금지"),
        ],
    )
    assert out.highlights[0].text_span == "위약금 300만원"
    assert out.highlights[0].severity == "red"


def test_judge_out_highlights_defaults_empty() -> None:
    out = JudgeOut(consensus="agree", severity="green", summary="s", recommendation="r")
    assert out.highlights == []


def test_verifier_out_verdict_literal() -> None:
    out = VerifierOut(verdict="pass", flags=[], rewritten=None)
    assert out.verdict == "pass"


def test_law_article_schema() -> None:
    a = LawArticle(
        article_id="labor_53",
        law_name="근로기준법",
        article_number="§53",
        label="연장근로의 한도",
        body="사용자는 ...",
        source_url="https://www.law.go.kr/...",
        dimension_keys=["overtime_premium"],
        category="labor_law",
    )
    assert a.dimension_keys == ["overtime_premium"]
