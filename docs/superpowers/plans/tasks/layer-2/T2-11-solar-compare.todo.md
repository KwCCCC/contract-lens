---
name: T2-11-solar-compare
layer: 2
spec_refs: [spec-9 D-3, spec-9 §7.5]
depends_on: [T1-09-upstage-chat]
status: todo
---

# T2-11 — per-card Solar 비교 (통합 JSON)

**Goal:** `analysis/compare.py` 에 `compare_card(clause, hits, dimensions) -> ComparisonOutput` — per-card 1 chat + JSON mode + temperature=0 + 통합 출력 (comparable + severity + summary + commentary + comparisons.{standard,precedent,stat} + highlights[]) + prompt contract 10 안전 룰.

## Files

- Create: `backend/src/app/analysis/compare.py`
- Create: `backend/src/app/analysis/prompts/compare_card.md` (시스템 프롬프트, 안전 룰 10)
- Create: `backend/tests/analysis/test_compare.py`

## Acceptance test

```python
# tests/analysis/test_compare.py
import pytest
from app.analysis.compare import compare_card, ComparisonOutput, SYSTEM_PROMPT

def test_compare_returns_full_output(monkeypatch):
    _mock_solar_chat_compare(monkeypatch, {
        "comparable": True,
        "severity": "amber",
        "summary": "최저시급 미달 가능성",
        "commentary": "...",
        "comparisons": {
            "standard": {"text": "...", "diff": "..."},
            "precedent": None,
            "stat": {"value": 0.7, "label": "동종업계 70%"},
        },
        "highlights": [{"start": 0, "end": 5, "kind": "risk"}],
    })
    out = compare_card(clause_text="월급 100만원", hits=_dummy_hits(), dimensions=["wage_weekly_rest"])
    assert isinstance(out, ComparisonOutput)
    assert out.severity == "amber"
    assert out.comparable is True

def test_compare_incomparable_returns_no_diffs(monkeypatch):
    _mock_solar_chat_compare(monkeypatch, {
        "comparable": False,
        "severity": "green",
        "summary": "비교 대상 없음",
        "commentary": "",
        "comparisons": {"standard": None, "precedent": None, "stat": None},
        "highlights": [],
    })
    out = compare_card(clause_text="기타 특약", hits=_empty_hits(), dimensions=[])
    assert out.comparable is False
    assert out.comparisons.standard is None

def test_solar_called_with_temperature_zero_json_mode(monkeypatch):
    captured = {}
    def _capture(**kwargs):
        captured.update(kwargs)
        return _ok_compare()
    monkeypatch.setattr("app.analysis.compare.solar_chat", _capture)
    compare_card(clause_text="x", hits=_empty_hits(), dimensions=["wage_weekly_rest"])
    assert captured["temperature"] == 0
    assert captured["response_format"]["type"] == "json_object"

def test_prompt_contract_10_safety_rules():
    # spec-9 §7.5: 10개 안전 룰 (위법 판단 금지, 비교 사실만, 변호사 상담 권고 등)
    rules_keywords = ["위법", "비교", "변호사", "사실", "추측", "단정", "법률", "조언", "분쟁", "근거"]
    matches = sum(1 for kw in rules_keywords if kw in SYSTEM_PROMPT)
    assert matches >= 8

def test_compare_one_chat_per_card(monkeypatch):
    call_count = {"n": 0}
    def _count(**kwargs):
        call_count["n"] += 1
        return _ok_compare()
    monkeypatch.setattr("app.analysis.compare.solar_chat", _count)
    compare_card(clause_text="x", hits=_dummy_hits(), dimensions=["wage_weekly_rest"])
    assert call_count["n"] == 1
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: per-card 1 chat (call_count assertion)
- [ ] G-3: mypy strict + ruff clean. `ComparisonOutput` Pydantic + Literal["red","amber","green"]
- [ ] G-4: spec-9 §7.5 안전 룰 10 = prompt 내 변호사법 회피 키워드 (위법/단정/추측 금지) 명시

## Implementation pointer

- spec-9 D-3: per-card 1 chat + 통합 출력 = 토큰 비용 절감 + N+1 호출 방지
- spec-9 §7.5: 안전 룰 10 — 변호사법 §109 회피 (법률 판단 금지, 비교 사실만 제공, 우려 시 변호사 상담 권고)
- output 스키마: `comparable: bool`, `severity: "red"|"amber"|"green"`, `summary: str`, `commentary: str`, `comparisons.{standard,precedent,stat}: cell|null`, `highlights: list[{start,end,kind}]`
- hits 입력 = T2-10 RetrievalHits — top-3 hit 의 본문을 prompt 에 inline
- 호출 = `solar_chat(model="solar-pro-3", messages=[...], temperature=0, response_format={"type": "json_object"})`
