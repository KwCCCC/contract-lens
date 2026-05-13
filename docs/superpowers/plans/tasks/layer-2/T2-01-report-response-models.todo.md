---
name: T2-01-report-response-models
layer: 2
spec_refs: [spec-10 §7.1, spec-9 D-5]
depends_on: [T1-16-domain-constants]
status: todo
---

# T2-01 — ReportResponse 8 Pydantic 단일 파일

**Goal:** `api/models/report.py` 에 ReportResponse 와 8 보조 클래스 (Mark / Paragraph / ClauseMetadata / StandardCell / PrecedentCell / StatCell / Comparisons / ClauseCard / RiskSummary) 를 단일 파일로 정의 + json schema dump 호환 (Layer 3 의 openapi 스키마 추출 도구가 직접 입력).

## Files

- Create: `backend/src/app/api/__init__.py`, `backend/src/app/api/models/__init__.py`, `backend/src/app/api/models/report.py`
- Create: `backend/tests/api/__init__.py`, `backend/tests/api/test_report_models.py`

## Acceptance test

```python
# tests/api/test_report_models.py
from app.api.models.report import (
    ReportResponse, Mark, Paragraph, ClauseMetadata,
    StandardCell, PrecedentCell, StatCell, Comparisons,
    ClauseCard, RiskSummary,
)

def test_report_response_minimal_roundtrip():
    rr = ReportResponse(
        contract_type="employment",
        parties_count=2,
        carded_clauses=1,
        risk_summary=RiskSummary(total_clauses=1, red=0, amber=0, green=1, overall="low"),
        cards=[ClauseCard(
            id="c-1", title="제1조", paragraphs=[Paragraph(text="...", marks=[])],
            metadata=ClauseMetadata(severity="green", comparable=True, dimensions=["wage_weekly_rest"]),
            comparisons=Comparisons(standard=None, precedent=None, stat=None),
            summary="...", commentary="...",
        )],
    )
    dumped = rr.model_dump_json()
    rr2 = ReportResponse.model_validate_json(dumped)
    assert rr2.cards[0].id == "c-1"

def test_json_schema_dump_callable():
    schema = ReportResponse.model_json_schema()
    assert "$defs" in schema
    assert "ClauseCard" in schema["$defs"]

def test_risk_summary_overall_enum():
    rs = RiskSummary(total_clauses=5, red=0, amber=0, green=5, overall="low")
    assert rs.overall == "low"

def test_clause_metadata_severity_enum():
    cm = ClauseMetadata(severity="red", comparable=True, dimensions=["wage_weekly_rest"])
    assert cm.severity == "red"

def test_comparison_cells_optional():
    cmp = Comparisons(standard=None, precedent=None, stat=None)
    assert cmp.standard is None
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: N/A (모델 자체가 unit)
- [ ] G-3: mypy strict + ruff clean. 모든 필드 명시 타입
- [ ] G-4: spec-10 §7.1 의 8 클래스 + RiskSummary + ReportResponse = 총 10 정의 `grep -c "^class " report.py` == 10

## Implementation pointer

- spec-10 §7.1: Pydantic 클래스 표
- spec-9 D-5: RiskSummary 가중합 — `red` `amber` `green` `total_clauses` `overall: Literal["low","medium","high"]`
- ClauseMetadata.severity = `Literal["red","amber","green"]`
- ClauseMetadata.dimensions = `list[str]` (T1-16 DIMENSION_META 의 key)
- Mark = `{ "start": int, "end": int, "kind": Literal["pii","risk","standard","precedent"] }`
- Paragraph = `{ "text": str, "marks": list[Mark] }`
- 3 ComparisonCell subclass (StandardCell, PrecedentCell, StatCell) 는 공통 base 없이 각자 필드 — Comparisons 가 Optional 로 안음
- 모든 클래스 `model_config = ConfigDict(extra="forbid")` — Layer 3 openapi schema dump 안전
