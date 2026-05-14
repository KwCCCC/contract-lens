from __future__ import annotations

from datetime import date
from pathlib import Path

from app.domain.seed_loader import load_cases

_CASE_JSON = Path("seed/precedents.json")


def test_case_seed_loadable() -> None:
    rows = load_cases(_CASE_JSON)
    assert len(rows) >= 115


def test_risk_critical_dimensions_present() -> None:
    rows = load_cases(_CASE_JSON)
    dims = {r.dimension_key for r in rows}
    assert "penalty_predetermined" in dims
    assert "dismissal" in dims
    assert "non_compete" in dims


def test_decided_at_is_date() -> None:
    rows = load_cases(_CASE_JSON)
    for r in rows:
        assert isinstance(r.decided_at, date)


def test_dim_distribution_meets_targets() -> None:
    rows = load_cases(_CASE_JSON)
    from collections import Counter

    by_dim = Counter(r.dimension_key for r in rows)
    assert by_dim["probation"] >= 15
    assert by_dim["social_insurance"] >= 14
    assert by_dim["dismissal"] >= 15
    assert by_dim["overtime_premium"] >= 12
    assert by_dim["wage_weekly_rest"] >= 12
    assert by_dim["contract_period"] >= 11
    assert by_dim["penalty_predetermined"] >= 13
    assert by_dim["severance_pay"] >= 10
    assert by_dim["annual_leave"] >= 7
    assert by_dim["non_compete"] >= 8


def test_synth_cases_use_safe_law_go_kr_url() -> None:
    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]
    assert len(synth) >= 60
    for r in synth:
        assert "law.go.kr" in r.source


def test_synth_case_no_pattern() -> None:
    import re

    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]
    pattern = re.compile(r"^20\d{2}(다|도|두|나|가합|가단|노|구합)\d{4,6}$")
    for r in synth:
        assert pattern.match(r.case_no), f"비표준 case_no: {r.case_no}"


def test_synth_no_case_no_collision_with_existing() -> None:
    rows = load_cases(_CASE_JSON)
    synth_nos = [r.case_no for r in rows if r.id.startswith("case_synth_")]
    existing_nos = [r.case_no for r in rows if not r.id.startswith("case_synth_")]
    assert len(set(synth_nos) & set(existing_nos)) == 0


def test_synth_summary_length() -> None:
    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]
    for r in synth:
        assert 150 <= len(r.summary) <= 400, f"summary 길이 이상: {r.id} ({len(r.summary)}자)"


def test_synth_court_distribution() -> None:
    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]
    from collections import Counter

    courts = Counter(r.court for r in synth)
    supreme = sum(v for k, v in courts.items() if "대법원" in k)
    high = sum(v for k, v in courts.items() if "고등법원" in k or "고법" in k)
    district = sum(v for k, v in courts.items() if "지방법원" in k or "지원" in k or "재판부" in k)

    assert 10 <= supreme <= 20
    assert 16 <= high <= 26
    assert 19 <= district <= 29


def test_synth_dramatic_keywords_present() -> None:
    """spec §5.4 의 dramatic 패턴 적용 건수가 신규 60 건 중 ≥ 20 인지 키워드 휴리스틱으로 검증."""
    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]

    dramatic_keywords = (
        "무효",
        "기각",
        "위반",
        "부당해고",
        "위장도급",
        "공서양속",
        "직업선택의 자유",
        "최저임금",
        "갱신기대권",
        "전부 인정",
        "전부 인용",
        "위자료",
        "인용",
        "취소",
    )
    matched = [r for r in synth if any(kw in r.summary for kw in dramatic_keywords)]
    assert len(matched) >= 20, f"dramatic 패턴 부족: {len(matched)}/60"


def test_synth_decided_at_recency() -> None:
    rows = load_cases(_CASE_JSON)
    synth = [r for r in rows if r.id.startswith("case_synth_")]
    recent = [r for r in synth if 2022 <= r.decided_at.year <= 2025]
    assert len(recent) >= 30, f"최근 4년(2022-2025) 건수 부족: {len(recent)}/60"
