---
name: T2-09-classify-dimensions
layer: 2
spec_refs: [spec-9 D-1, spec-9 §7.4]
depends_on: [T1-09-upstage-chat, T1-16-domain-constants]
status: todo
---

# T2-09 — Solar 조항 ↔ dimension 매핑 (classifying stage)

**Goal:** `analysis/classify.py` 에 `classify_dimensions(clauses: list[Clause]) -> list[ClauseDim]` — Solar batch chat 1회 호출 + prompt 안전 룰 7 (risk-critical bias) + 출력 `dimension_keys_raw: list[str]` + `normalized()` (DIMENSION_META 미존재 silent drop + WARN log) + temperature=0 + JSON mode.

## Files

- Create: `backend/src/app/analysis/classify.py`
- Create: `backend/tests/analysis/test_classify.py`
- Create: `backend/src/app/analysis/prompts/classify_dimensions.md` (시스템 프롬프트, 안전 룰 7)

## Acceptance test

```python
# tests/analysis/test_classify.py
import pytest
from app.analysis.classify import classify_dimensions, ClauseDim
from app.analysis.types import Clause

def test_classify_returns_dim_per_clause(monkeypatch):
    _mock_solar_chat_response(monkeypatch, [
        {"clause_id": "c-1", "dimensions": ["wage_weekly_rest"]},
        {"clause_id": "c-2", "dimensions": ["dismissal", "severance_pay"]},
    ])
    clauses = [Clause(id="c-1", text="월급 200만원"), Clause(id="c-2", text="해고 30일 전 통지")]
    result = classify_dimensions(clauses)
    assert len(result) == 2
    assert result[0].dimension_keys == ["wage_weekly_rest"]
    assert "dismissal" in result[1].dimension_keys

def test_unknown_dimension_silent_dropped_with_warn(monkeypatch, caplog):
    _mock_solar_chat_response(monkeypatch, [
        {"clause_id": "c-1", "dimensions": ["wage_weekly_rest", "not_a_real_dim"]},
    ])
    clauses = [Clause(id="c-1", text="...")]
    with caplog.at_level("WARNING"):
        result = classify_dimensions(clauses)
    assert result[0].dimension_keys == ["wage_weekly_rest"]
    assert "not_a_real_dim" in caplog.text

def test_solar_called_with_temperature_zero(monkeypatch):
    captured = {}
    def _capture(**kwargs):
        captured.update(kwargs)
        return _ok_response()
    monkeypatch.setattr("app.analysis.classify.solar_chat", _capture)
    classify_dimensions([Clause(id="c-1", text="x")])
    assert captured.get("temperature") == 0
    assert captured.get("response_format", {}).get("type") == "json_object"

def test_risk_critical_keywords_in_prompt():
    # spec-9 §7.4 안전 룰 7: 위약/해고/경업 키워드 우선 매핑
    from app.analysis.classify import SYSTEM_PROMPT
    for kw in ["위약", "해고", "경업"]:
        assert kw in SYSTEM_PROMPT
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: solar_chat mock 호출 시 단일 batch 1회 (clause 개수와 무관)
- [ ] G-3: mypy strict + ruff clean. `ClauseDim = dataclass(frozen=True) { id, dimension_keys_raw, dimension_keys }`
- [ ] G-4: spec-9 §7.4 안전 룰 7 = SYSTEM_PROMPT 에 위약/해고/경업/근로시간/임금/갱신/관할 7 키워드 포함

## Implementation pointer

- spec-9 D-1: classify_dimensions = Solar 1 batch chat. clause 100 까지 1회 호출 가능
- spec-9 §7.4: prompt 안전 룰 7 — risk-critical bias = silent miss 시 WARN log
- output JSON 스키마: `{ "items": [ { "clause_id": "...", "dimensions": ["wage_weekly_rest", "dismissal"] } ] }`
- `normalized()`: T1-16 DIMENSION_META 의 key set 으로 필터. silent drop + `logger.warning("unknown dimension %s for clause %s", dim, cid)`
- 호출 = `solar_chat(model="solar-pro-3", messages=[...], temperature=0, response_format={"type": "json_object"})`

## Block reason (worker=controller-direct, 2026-05-13T07:25:31Z)

spec-9 §3.2~3.4 SSOT 완전 별개 설계: spec async _classify_dimensions(clients, extract_result, parties) -> list[ClassifiedClause] ↔ task sync classify_dimensions(clauses: list[Clause]) -> list[ClauseDim]. data type 도 별개 (spec ExtractedClause/ClassifiedClause ↔ task Clause/ClauseDim). prompt 룰도 다름 (spec §3.3 의 10 dimension 인라인 정의 vs task '안전 룰 7'). T2-08/10/11/12 와 묶음 결정 필요 (spec §2.2 의 단일 분석 helper chain 의 부분). Tier 3 일괄 결정 요청.
