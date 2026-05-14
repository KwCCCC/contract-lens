"""sample-4-complex.html 콘텐츠 검증."""
from __future__ import annotations

from pathlib import Path

HTML_PATH = Path(__file__).resolve().parents[1] / "sample-4-complex.html"


def _html() -> str:
    return HTML_PATH.read_text(encoding="utf-8")


def test_html_exists() -> None:
    assert HTML_PATH.exists()


def test_html_contains_dummy_fields() -> None:
    h = _html()
    for keyword in [
        "(주)스타티오",
        "김민수",
        "이지영",
        "마케팅 콘텐츠 매니저",
        "2,800,000",
        "09:00",
        "18:00",
        "서울특별시 강남구",
        "2026-06-01",
        "2027-05-31",
    ]:
        assert keyword in h, f"missing keyword: {keyword}"


def test_html_contains_payroll_table_on_page2() -> None:
    h = _html()
    assert "임금명세표" in h
    assert "page-break" in h or "page-break-before" in h
    for item in ["기본급", "식대", "교통비", "국민연금", "건강보험", "소득세", "실수령"]:
        assert item in h, f"missing payroll item: {item}"


def test_html_has_stamp_and_signature_overlays() -> None:
    h = _html()
    assert h.count('data-asset="stamp-company"') >= 1
    assert h.count('data-asset="stamp-ceo"') >= 1
    assert h.count('data-asset="stamp-ceo-table"') >= 1
    assert h.count('data-asset="signature-ceo"') >= 1
    assert h.count('data-asset="signature-employee"') >= 1


def test_html_has_handwritten_clauses() -> None:
    h = _html()
    for clause in [
        "수습기간 6개월",
        "수습 중 임금 80%",
        "야간/주말 근무 시 추가수당은 별도 협의",
        "퇴사 시 30일 전 서면 통보",
    ]:
        assert clause in h, f"missing handwritten clause: {clause}"
    assert "handwritten" in h


def test_html_has_rotation_and_overlap_styles() -> None:
    h = _html()
    assert "transform: rotate" in h or "transform:rotate" in h
    assert "position: absolute" in h or "position:absolute" in h
