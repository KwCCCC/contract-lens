from __future__ import annotations

from datetime import date

from app.services.assemble import (
    _locate_marks,
    _split_paragraphs,
    assemble_report,
    compute_risk_summary,
)
from app.services.classify import ClassifiedClause, ExtractedClause
from app.services.comparison import (
    SolarComparisonCell,
    SolarComparisonOutput,
    SolarComparisons,
    SolarHighlight,
)
from app.services.retrieval import CollectionHit, RetrievedHits


def _clause(
    cid: str = "c-1",
    text: str = "월 100만원\n주 5일",
    order: int = 1,
    page: int = 1,
) -> ExtractedClause:
    return ExtractedClause(id=cid, clause_text=text, clause_order=order, page=page)


def _card(
    cid: str = "c-1",
    text: str = "월 100만원\n주 5일",
    dims: list[str] | None = None,
) -> ClassifiedClause:
    return ClassifiedClause(
        clause=_clause(cid, text),
        dimension_keys=dims if dims is not None else ["wage_weekly_rest"],
    )


def _solar(
    *,
    severity: str = "amber",
    comparable: bool = True,
    standard_relevant: bool = False,
    highlights: list[SolarHighlight] | None = None,
) -> SolarComparisonOutput:
    cell_nope = SolarComparisonCell(relevant=False, reason="미가용")
    std = (
        SolarComparisonCell(relevant=True, diff_text="표준 200만원 대비 100만원")
        if standard_relevant
        else cell_nope
    )
    return SolarComparisonOutput.model_validate(
        {
            "comparable": comparable,
            "severity": severity,
            "summary": "표준 미달",
            "commentary": "...",
            "comparisons": SolarComparisons(
                standard=std, precedent=cell_nope, stat=cell_nope
            ).model_dump(),
            "highlights": [h.model_dump() for h in (highlights or [])],
        }
    )


def _standard_hit() -> CollectionHit:
    return CollectionHit(
        base_id="std-wage",
        chroma_id="std-wage__wage_weekly_rest",
        metadata={
            "base_id": "std-wage",
            "source_url": "https://www.moel.go.kr/x",
            "source_title": "근로계약 표준",
            "contract_type": "labor_regular",
        },
        document_text="월 200만원 지급",
    )


def _precedent_hit() -> CollectionHit:
    return CollectionHit(
        base_id="case-1",
        chroma_id="case-1",
        metadata={
            "id": "case-1",
            "source_url": "https://www.law.go.kr/c1",
            "court": "대법원",
            "decided_at_iso": "2022-01-01",
            "case_number": "2022다1",
        },
        document_text="해고 예고 의무",
    )


def _stat_hit() -> CollectionHit:
    return CollectionHit(
        base_id="st-1",
        chroma_id="st-1",
        metadata={
            "id": "st-1",
            "source_url": "https://kostat.go.kr/x",
            "value_label": "중위 280",
            "industry_or_total": "제조",
            "year": 2024,
        },
        document_text="중위 280",
    )


def test_split_paragraphs_strips_blank_lines() -> None:
    assert _split_paragraphs("a\n\n  b  \n\nc") == ["a", "b", "c"]


def test_locate_marks_matches_substring_first_paragraph_only() -> None:
    paragraphs = ["월 100만원", "100만원은 표준 미달"]
    highlights = [
        SolarHighlight(text_span="100만원", severity="amber", reason="표준 미달")
    ]
    located = _locate_marks(paragraphs, highlights)
    assert len(located[0]) == 1
    assert located[0][0].text_span == "100만원"
    assert located[1] == []


def test_locate_marks_drops_when_span_not_found() -> None:
    located = _locate_marks(
        ["월 100만원"],
        [SolarHighlight(text_span="없는 문구", severity="amber", reason="x")],
    )
    assert located == [[]]


def test_locate_marks_normalizes_whitespace() -> None:
    """공백 차이를 무시하고 매칭하며, text_span 은 원본 부분문자열로 돌려준다."""
    located = _locate_marks(
        ["근로계약을 체결한 다"],
        [SolarHighlight(text_span="체결한다", severity="red", reason="x")],
    )
    assert len(located[0]) == 1
    assert located[0][0].text_span == "체결한 다"
    assert located[0][0].severity == "red"


def test_locate_marks_spans_paragraph_boundary() -> None:
    r"""문단 경계(\n)를 가로지르는 highlight 는 문단별 Mark 로 쪼개 배치한다."""
    located = _locate_marks(
        ["가입하고 보험료", "중 사용자 부담분"],
        [SolarHighlight(text_span="보험료중 사용자", severity="amber", reason="r")],
    )
    assert [m.text_span for m in located[0]] == ["보험료"]
    assert [m.text_span for m in located[1]] == ["중 사용자"]
    assert located[0][0].severity == "amber"
    assert located[1][0].reason == "r"


def test_compute_risk_summary_scoring() -> None:
    # red*3 + amber*1 = 0 → low
    r0 = compute_risk_summary([], total_clauses=5)
    assert r0.level == "low"
    assert r0.total_clauses == 5


def test_assemble_report_includes_all_ie_clauses() -> None:
    cards = [_card("c-1"), _card("c-2", text="기타 특약", dims=[])]
    retrieved = [
        RetrievedHits(standard=None, precedent=None, stat=None),
        RetrievedHits(standard=None, precedent=None, stat=None),
    ]
    outputs = [
        _solar(severity="green", comparable=True),
        _solar(severity="green", comparable=False),
    ]
    report = assemble_report(
        ie_clauses=[_clause("c-1"), _clause("c-2", text="x")],
        cards=cards,
        retrieved=retrieved,
        solar_outputs=outputs,
    )
    assert report.risk_summary.total_clauses == 2
    assert report.risk_summary.green_count == 1
    # 원본 조항은 모두 노출 (분석 안 된 것은 severity=green fallback)
    assert len(report.clauses) == 2


def test_assemble_report_keeps_green_in_clauses() -> None:
    cards = [_card("c-1"), _card("c-2", text="해고 30일")]
    retrieved = [
        RetrievedHits(standard=None, precedent=None, stat=None),
        RetrievedHits(standard=None, precedent=None, stat=None),
    ]
    outputs = [
        _solar(severity="green", comparable=True),
        _solar(severity="amber", comparable=True),
    ]
    report = assemble_report(
        ie_clauses=[_clause("c-1"), _clause("c-2")],
        cards=cards,
        retrieved=retrieved,
        solar_outputs=outputs,
    )
    assert len(report.clauses) == 2
    assert [c.severity for c in report.clauses] == ["green", "amber"]
    assert report.risk_summary.amber_count == 1
    assert report.risk_summary.green_count == 1


def test_assemble_report_score_high() -> None:
    cards = [_card(f"c-{i}") for i in range(2)]
    retrieved = [
        RetrievedHits(standard=None, precedent=None, stat=None) for _ in cards
    ]
    outputs = [
        _solar(severity="red", comparable=True),
        _solar(severity="red", comparable=True),
    ]
    report = assemble_report(
        ie_clauses=[_clause(c.clause.id) for c in cards],
        cards=cards,
        retrieved=retrieved,
        solar_outputs=outputs,
    )
    # red*3+amber*1 = 6 → high
    assert report.risk_summary.score == 6
    assert report.risk_summary.level == "high"


def test_assemble_report_score_medium() -> None:
    cards = [_card("c-1")]
    retrieved = [RetrievedHits(standard=None, precedent=None, stat=None)]
    outputs = [_solar(severity="red", comparable=True)]
    report = assemble_report(
        ie_clauses=[_clause("c-1")],
        cards=cards,
        retrieved=retrieved,
        solar_outputs=outputs,
    )
    # red*3 = 3 → medium
    assert report.risk_summary.level == "medium"


def test_assemble_clause_attaches_standard_hit() -> None:
    cards = [_card("c-1")]
    retrieved = [
        RetrievedHits(standard=_standard_hit(), precedent=None, stat=None)
    ]
    outputs = [
        _solar(severity="amber", comparable=True, standard_relevant=True)
    ]
    report = assemble_report(
        ie_clauses=[_clause("c-1")],
        cards=cards,
        retrieved=retrieved,
        solar_outputs=outputs,
    )
    cc = report.clauses[0]
    assert cc.severity == "amber"
    assert cc.comparisons.standard.relevant is True
    assert cc.comparisons.standard.source_id == "std-wage"
    assert cc.comparisons.standard.source_url == "https://www.moel.go.kr/x"
    assert cc.comparisons.precedent.relevant is False


def test_assemble_clause_precedent_decoded_date() -> None:
    cards = [_card("c-1")]
    retrieved = [
        RetrievedHits(
            standard=None,
            precedent=_precedent_hit(),
            stat=None,
        )
    ]
    outputs = [
        SolarComparisonOutput.model_validate(
            {
                "comparable": True,
                "severity": "amber",
                "summary": "판례 관련",
                "commentary": "...",
                "comparisons": {
                    "standard": {"relevant": False, "reason": "미가용"},
                    "precedent": {"relevant": True, "diff_text": "본 계약과 차이"},
                    "stat": {"relevant": False, "reason": "미가용"},
                },
                "highlights": [],
            }
        )
    ]
    report = assemble_report(
        ie_clauses=[_clause("c-1")],
        cards=cards,
        retrieved=retrieved,
        solar_outputs=outputs,
    )
    cell = report.clauses[0].comparisons.precedent
    assert cell.relevant is True
    assert cell.court == "대법원"
    assert cell.decided_at == date(2022, 1, 1)
    assert cell.case_number == "2022다1"


def test_assemble_clause_stat_attaches_metadata() -> None:
    cards = [_card("c-1")]
    retrieved = [
        RetrievedHits(standard=None, precedent=None, stat=_stat_hit())
    ]
    outputs = [
        SolarComparisonOutput.model_validate(
            {
                "comparable": True,
                "severity": "amber",
                "summary": "통계",
                "commentary": "...",
                "comparisons": {
                    "standard": {"relevant": False, "reason": "미가용"},
                    "precedent": {"relevant": False, "reason": "미가용"},
                    "stat": {"relevant": True, "diff_text": "동종업계 280만원"},
                },
                "highlights": [],
            }
        )
    ]
    report = assemble_report(
        ie_clauses=[_clause("c-1")],
        cards=cards,
        retrieved=retrieved,
        solar_outputs=outputs,
    )
    cell = report.clauses[0].comparisons.stat
    assert cell.relevant is True
    assert cell.value_label == "중위 280"
    assert cell.industry == "제조"
    assert cell.year == 2024


def test_assemble_report_failed_card_renders_amber_and_counted() -> None:
    """분석에 실패한 카드는 green 으로 숨기지 않고 amber 로 노출하며 위험도에 카운트한다."""
    cards = [_card("c-1"), _card("c-2", text="해고 30일")]
    retrieved = [
        RetrievedHits(standard=None, precedent=None, stat=None),
        RetrievedHits(standard=None, precedent=None, stat=None),
    ]
    outputs = [
        _solar(severity="green", comparable=False),
        _solar(severity="green", comparable=True),
    ]
    report = assemble_report(
        ie_clauses=[_clause("c-1"), _clause("c-2", text="해고 30일")],
        cards=cards,
        retrieved=retrieved,
        solar_outputs=outputs,
        failed_card_ids=frozenset({"c-1"}),
    )
    failed = next(c for c in report.clauses if c.clause_order == 1)
    assert failed.severity == "amber"
    assert failed.summary != ""
    assert report.risk_summary.amber_count == 1


def test_assemble_report_failed_card_distinct_from_unanalyzed() -> None:
    """failed_card_ids 에 없는 미분석 조항은 기존대로 green fallback 을 유지한다."""
    cards = [_card("c-1")]
    retrieved = [RetrievedHits(standard=None, precedent=None, stat=None)]
    outputs = [_solar(severity="green", comparable=False)]
    report = assemble_report(
        ie_clauses=[_clause("c-1"), _clause("c-2", text="기타 특약")],
        cards=cards,
        retrieved=retrieved,
        solar_outputs=outputs,
    )
    assert [c.severity for c in report.clauses] == ["green", "green"]
    assert report.risk_summary.amber_count == 0


def test_assemble_clause_highlights_become_marks() -> None:
    highlights = [SolarHighlight(text_span="100만원", severity="amber", reason="표준 미달")]
    cards = [_card("c-1", text="월 100만원\n주 5일")]
    retrieved = [RetrievedHits(standard=None, precedent=None, stat=None)]
    outputs = [_solar(severity="amber", comparable=True, highlights=highlights)]
    report = assemble_report(
        ie_clauses=[_clause("c-1")],
        cards=cards,
        retrieved=retrieved,
        solar_outputs=outputs,
    )
    paras = report.clauses[0].paragraphs
    assert paras[0].text == "월 100만원"
    assert len(paras[0].marks) == 1
    assert paras[0].marks[0].text_span == "100만원"
    assert paras[1].marks == []
