---
name: T2-12-assemble-report
layer: 2
spec_refs: [spec-9 D-4]
depends_on: [T2-01-report-response-models, T2-09-classify-dimensions, T2-10-hybrid-retrieve, T2-11-solar-compare]
status: todo
---

# T2-12 — ReportResponse 조립 + RiskSummary 가중합

**Goal:** `analysis/assemble.py` 에 `assemble_report(clauses, dims, hits_per_card, compare_per_card, contract_type, parties_count) -> ReportResponse` — ClauseCard 리스트 생성 + RiskSummary 가중합 (red×3 + amber×1 → low/medium/high 임계) + carded N=0 → `NoClausesError` raise.

## Files

- Create: `backend/src/app/analysis/assemble.py`
- Create: `backend/tests/analysis/test_assemble.py`

## Acceptance test

```python
# tests/analysis/test_assemble.py
import pytest
from app.analysis.assemble import assemble_report, _weighted_overall
from app.analysis.errors import NoClausesError

def test_assemble_minimal_report():
    rr = assemble_report(
        clauses=[_clause("c-1", "월급 200만원")],
        dims={"c-1": ["wage_weekly_rest"]},
        hits_per_card={"c-1": _empty_hits()},
        compare_per_card={"c-1": _ok_compare(severity="green", comparable=True)},
        contract_type="employment",
        parties_count=2,
    )
    assert rr.carded_clauses == 1
    assert rr.risk_summary.overall == "low"

def test_no_carded_clauses_raises():
    with pytest.raises(NoClausesError):
        assemble_report(
            clauses=[_clause("c-1", "...")],
            dims={"c-1": []},
            hits_per_card={"c-1": _empty_hits()},
            compare_per_card={"c-1": _ok_compare(severity="green", comparable=False)},
            contract_type="employment",
            parties_count=2,
        )

def test_weighted_red_1_amber_0_is_medium():
    # spec-9 D-4 가중합: red×3 + amber×1 = 3 → medium
    assert _weighted_overall(red=1, amber=0) == "medium"

def test_weighted_red_0_amber_4_is_medium():
    # red×3 + amber×1 = 4 → medium
    assert _weighted_overall(red=0, amber=4) == "medium"

def test_weighted_red_2_amber_0_is_high():
    # red×3 + amber×1 = 6 → high
    assert _weighted_overall(red=2, amber=0) == "high"

def test_weighted_red_0_amber_0_is_low():
    assert _weighted_overall(red=0, amber=0) == "low"

def test_card_marks_pii_excluded():
    # PII 마스킹은 prebake 단계 (T2-20), assemble 은 redacted 입력 가정
    rr = assemble_report(
        clauses=[_clause("c-1", "***-**-***** 사업자")],
        dims={"c-1": ["biz"]},
        hits_per_card={"c-1": _empty_hits()},
        compare_per_card={"c-1": _ok_compare()},
        contract_type="employment",
        parties_count=2,
    )
    assert "***" in rr.cards[0].paragraphs[0].text
```

## DoD

- [ ] G-1: 7 test 통과
- [ ] G-2: 가중합 임계 = low<3, medium<6, high>=6 (4 case 모두 통과)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-9 D-4 가중합 룰 + carded N=0 → NoClausesError 라인 1군데 정의

## Implementation pointer

- spec-9 D-4: `score = red*3 + amber*1`, `low if score<3`, `medium if score<6`, `high otherwise`
- carded = `comparable=True` 인 card 수. N=0 = 모든 조항이 비교 불가 → 사용자에게 "분석할 조항이 없음" 안내 (Layer 3 의 410 응답)
- ClauseCard.id = clause.id (T2-08 의 extract 단계 부여)
- ClauseCard.paragraphs[].marks = compare 의 highlights + (별도 PII mark 가 있다면) — 본 단계는 compare 의 highlight 만 옮김
- 가중합 1군데 정의 = `def _weighted_overall(red: int, amber: int) -> Literal["low","medium","high"]`
