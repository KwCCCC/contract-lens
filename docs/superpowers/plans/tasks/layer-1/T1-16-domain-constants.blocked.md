---
name: T1-16-domain-constants
layer: 1
spec_refs: [spec-15 D-2, spec-10 §6]
depends_on: []
status: todo
---

# T1-16 — DIMENSION_META 10 dimension + STAGE_LABELS 9 한국어

**Goal:** `domain/constants.py` 의 `DIMENSION_META` (10 dimension, risk_critical 3종 표시: penalty_predetermined / dismissal / non_compete) + `STAGE_LABELS` (한국어 9 stage 라벨).

## Files

- Create: `backend/src/app/domain/__init__.py`, `backend/src/app/domain/constants.py`, `backend/tests/domain/__init__.py`, `backend/tests/domain/test_constants.py`

## Acceptance test

```python
# tests/domain/test_constants.py
from app.domain.constants import DIMENSION_META, STAGE_LABELS, RISK_CRITICAL_KEYS

def test_dimension_count_is_10():
    assert len(DIMENSION_META) == 10

def test_dimension_keys_set():
    expected = {
        'penalty_predetermined', 'dismissal', 'non_compete',
        'working_hours', 'wage', 'probation', 'weekly_holiday',
        'annual_leave', 'overtime', 'termination_notice',
    }
    assert set(DIMENSION_META.keys()) == expected

def test_risk_critical_keys():
    # spec-15 D-2: risk_critical = 3종 (penalty_predetermined / dismissal / non_compete)
    assert RISK_CRITICAL_KEYS == frozenset({
        'penalty_predetermined', 'dismissal', 'non_compete',
    })
    for key in RISK_CRITICAL_KEYS:
        assert DIMENSION_META[key]['risk_critical'] is True

def test_dimension_meta_required_fields():
    for key, meta in DIMENSION_META.items():
        assert 'label_ko' in meta
        assert 'risk_critical' in meta
        assert isinstance(meta['label_ko'], str)
        assert isinstance(meta['risk_critical'], bool)

def test_stage_labels_count_is_9():
    # spec-10 §6: 9 stage = uploading/queued/parsing/extracting/classifying/comparing/composing/done/failed
    assert len(STAGE_LABELS) == 9

def test_stage_labels_korean():
    assert all(isinstance(v, str) for v in STAGE_LABELS.values())
    expected_keys = {
        'uploading', 'queued', 'parsing', 'extracting', 'classifying',
        'comparing', 'composing', 'done', 'failed',
    }
    assert set(STAGE_LABELS.keys()) == expected_keys
```

## DoD

- [ ] G-1: 6 test 통과
- [ ] G-2: DIMENSION_META 의 모든 key 가 spec-15 D-2 표 와 1:1 매칭 (수동 검증 + test 자동화)
- [ ] G-3: mypy strict + ruff clean. `DIMENSION_META: dict[str, DimensionMeta]` (TypedDict)
- [ ] G-4: spec-15 D-2 — 10 dimension 표, spec-10 §6 — 9 stage 라벨 표 1:1

## Implementation pointer

- spec-15 D-2: 10 dimension 표
  - `penalty_predetermined` (위약 예정) — risk_critical=True
  - `dismissal` (부당해고) — risk_critical=True
  - `non_compete` (경업 금지) — risk_critical=True
  - `working_hours` (근로시간)
  - `wage` (임금)
  - `probation` (수습)
  - `weekly_holiday` (주휴일)
  - `annual_leave` (연차)
  - `overtime` (연장근로)
  - `termination_notice` (해고 예고)
- spec-10 §6: 9 stage 라벨 (한국어)
  - uploading: "업로드 중"
  - queued: "대기 중"
  - parsing: "문서 파싱"
  - extracting: "조항 추출"
  - classifying: "계약 종류 분류"
  - comparing: "표준·판례 비교"
  - composing: "리포트 생성"
  - done: "완료"
  - failed: "실패"
- `DimensionMeta(TypedDict)`: label_ko: str, risk_critical: bool, description: str (optional)
- `RISK_CRITICAL_KEYS: frozenset[str]` — Layer 2 retrieval 점수 계산에서 가중치로 사용

## Block reason (worker=wt-377912, 2026-05-13T00:57:54Z)

T1-16 acceptance test 가 SSOT spec 과 충돌. (1) DIMENSION_META keys: task 는 working_hours/wage/weekly_holiday/overtime/termination_notice 명시, spec-15 §4 표는 wage_weekly_rest/contract_period/overtime_premium/social_insurance/severance_pay 정의 — 5 key 불일치. (2) STAGE_LABELS: task 는 9 stage (uploading/composing/failed 포함), spec-10 §5.1.1 은 10 stage (format_conversion/validate_post_conversion/retrieving/assembling 포함, failed/uploading/composing 없음). (3) 파일 경로: task=domain/constants.py 단일, spec-10 §5.1.1=backend/src/app/sse/stage_labels.py 별도. (4) spec_refs 의 spec-10 §6 은 job sub-resource endpoint 섹션으로 stage 와 무관. plan task 정의를 spec-15 §4 + spec-10 §5.1.1 기준으로 갱신 필요.
