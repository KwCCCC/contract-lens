---
name: T1-16-domain-constants
layer: 1
spec_refs: [spec-15 §4]
depends_on: []
status: todo
---

# T1-16 — DIMENSION_META 10 dimension + RISK_CRITICAL_KEYS 3종

**Goal:** `domain/constants.py` 의 `DIMENSION_META` (spec-15 §4 의 10 dimension snake_case + label_ko + risk_critical) + `RISK_CRITICAL_KEYS` (★ 3종 frozenset). STAGE_LABELS 는 본 task 가 아님 (T3-04 의 `sse/stage_labels.py` 별도, spec-10 §5.1.1).

## Files

- Create: `backend/src/app/domain/__init__.py`, `backend/src/app/domain/constants.py`, `backend/tests/domain/__init__.py`, `backend/tests/domain/test_constants.py`

## Acceptance test

```python
# tests/domain/test_constants.py
from app.domain.constants import DIMENSION_META, RISK_CRITICAL_KEYS

def test_dimension_count_is_10():
    assert len(DIMENSION_META) == 10

def test_dimension_keys_set():
    # spec-15 §4 — 10 dimension snake_case 영문
    expected = {
        'wage_weekly_rest', 'annual_leave', 'probation', 'penalty_predetermined',
        'dismissal', 'contract_period', 'non_compete', 'overtime_premium',
        'social_insurance', 'severance_pay',
    }
    assert set(DIMENSION_META.keys()) == expected

def test_risk_critical_keys():
    # spec-15 §4: ★ 3종 = penalty_predetermined / dismissal / non_compete
    assert RISK_CRITICAL_KEYS == frozenset({
        'penalty_predetermined', 'dismissal', 'non_compete',
    })
    for key in RISK_CRITICAL_KEYS:
        assert DIMENSION_META[key]['risk_critical'] is True
    # 나머지 7 dimension 은 risk_critical=False
    for key in set(DIMENSION_META) - RISK_CRITICAL_KEYS:
        assert DIMENSION_META[key]['risk_critical'] is False

def test_dimension_meta_required_fields():
    for key, meta in DIMENSION_META.items():
        assert 'label_ko' in meta
        assert 'risk_critical' in meta
        assert isinstance(meta['label_ko'], str)
        assert meta['label_ko'].strip(), f"empty label_ko for {key}"
        assert isinstance(meta['risk_critical'], bool)

def test_korean_labels_match_spec():
    # spec-15 §4 의 한국어 label 1:1
    assert DIMENSION_META['wage_weekly_rest']['label_ko'] == '임금·주휴수당'
    assert DIMENSION_META['annual_leave']['label_ko'] == '연차유급휴가'
    assert DIMENSION_META['probation']['label_ko'] == '수습기간'
    assert DIMENSION_META['penalty_predetermined']['label_ko'] == '위약금·손해배상 예정'
    assert DIMENSION_META['dismissal']['label_ko'] == '해고예고·해고사유'
    assert DIMENSION_META['contract_period']['label_ko'] == '계약기간·갱신'
    assert DIMENSION_META['non_compete']['label_ko'] == '경업금지'
    assert DIMENSION_META['overtime_premium']['label_ko'] == '가산수당 (연장/야간/휴일)'
    assert DIMENSION_META['social_insurance']['label_ko'] == '4대보험'
    assert DIMENSION_META['severance_pay']['label_ko'] == '퇴직금'
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: N/A
- [ ] G-3: mypy strict + ruff clean. `DIMENSION_META: dict[str, DimensionMeta]` (TypedDict)
- [ ] G-4: spec-15 §4 표 10 dimension 1:1 (key + label + risk_critical 모두). risk_critical=★ 3종 정확히.

## Implementation pointer

- spec-15 §4 표 (단일 SSOT, 한 글자 차이도 fail):
  | # | dimension_key | label_ko | risk_critical |
  |---|---|---|---|
  | 1 | `wage_weekly_rest` | 임금·주휴수당 | False |
  | 2 | `annual_leave` | 연차유급휴가 | False |
  | 3 | `probation` | 수습기간 | False |
  | 4 | `penalty_predetermined` | 위약금·손해배상 예정 | **True ★** |
  | 5 | `dismissal` | 해고예고·해고사유 | **True ★** |
  | 6 | `contract_period` | 계약기간·갱신 | False |
  | 7 | `non_compete` | 경업금지 | **True ★** |
  | 8 | `overtime_premium` | 가산수당 (연장/야간/휴일) | False |
  | 9 | `social_insurance` | 4대보험 | False |
  | 10 | `severance_pay` | 퇴직금 | False |
- `DimensionMeta(TypedDict)`:
  ```python
  class DimensionMeta(TypedDict):
      label_ko: str
      risk_critical: bool
  ```
- `RISK_CRITICAL_KEYS: frozenset[str] = frozenset({'penalty_predetermined', 'dismissal', 'non_compete'})` — Layer 2 retrieval 점수 가중치 사용
- 모듈 최상단에 `assert RISK_CRITICAL_KEYS <= set(DIMENSION_META)` (import 시점 검증)
- STAGE_LABELS / Stage enum 은 본 task 와 무관 (T3-04 의 `sse/stage_labels.py`)
