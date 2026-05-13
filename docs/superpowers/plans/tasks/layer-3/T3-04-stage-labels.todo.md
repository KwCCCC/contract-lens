---
name: T3-04-stage-labels
layer: 3
spec_refs: [spec-10 §5.1.1]
depends_on: [T0-06-sqlmodel-base]
status: todo
---

# T3-04 — STAGE_LABELS 한국어 10 stage single source

**Goal:** `backend/src/app/sse/stage_labels.py` 의 `STAGE_LABELS: dict[JobStage, str]` — spec-10 §5.1.1 의 10 stage 한국어 라벨 (`JobStage` enum 키 = `app.models.job.JobStage`). frontend 가 동일 source 를 OpenAPI 통해 받음. import 시점 검증으로 enum drift 즉시 발견.

## Files

- Create: `backend/src/app/sse/__init__.py`, `backend/src/app/sse/stage_labels.py`, `backend/tests/sse/__init__.py`, `backend/tests/sse/test_stage_labels.py`

## Acceptance test

```python
# tests/sse/test_stage_labels.py
from app.models.job import JobStage
from app.sse.stage_labels import STAGE_LABELS


def test_all_10_stages_present():
    assert set(STAGE_LABELS.keys()) == set(JobStage)
    assert len(STAGE_LABELS) == 10


def test_korean_labels_match_spec_10_5_1_1():
    # spec-10 §5.1.1 1:1 (한 글자 차이도 fail)
    assert STAGE_LABELS[JobStage.QUEUED]                    == "분석 요청 접수"
    assert STAGE_LABELS[JobStage.FORMAT_CONVERSION]         == "문서 형식 변환 중"
    assert STAGE_LABELS[JobStage.VALIDATE_POST_CONVERSION]  == "변환 무결성 검증 중"
    assert STAGE_LABELS[JobStage.PARSING]                   == "표·조항 구조 인식 중"
    assert STAGE_LABELS[JobStage.EXTRACTING]                == "근로 조건 항목 추출 중"
    assert STAGE_LABELS[JobStage.CLASSIFYING]               == "조항 토픽 분류 중"
    assert STAGE_LABELS[JobStage.RETRIEVING]                == "표준조항·판례·업종 통계 매칭 중"
    assert STAGE_LABELS[JobStage.COMPARING]                 == "표준·판례 대비 차이 해석 중"
    assert STAGE_LABELS[JobStage.ASSEMBLING]                == "분석 리포트 정리 중"
    assert STAGE_LABELS[JobStage.DONE]                      == "분석 완료"


def test_no_empty_label():
    for k, v in STAGE_LABELS.items():
        assert v.strip(), f"empty label for {k}"


def test_import_time_drift_guard():
    # 모듈 최상단 assert 가 enum drift 시 ImportError 로 fail
    import importlib

    import app.sse.stage_labels as mod
    importlib.reload(mod)  # smoke
    assert hasattr(mod, "STAGE_LABELS")
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: N/A
- [ ] G-3: mypy strict + ruff clean. `STAGE_LABELS: dict[JobStage, str]` 명시
- [ ] G-4: spec-10 §5.1.1 의 10 stage label 1:1 (한 글자 차이도 fail). `JobStage` enum 키 = `app.models.job.JobStage` 와 동일 set

## Implementation pointer

- spec-10 §5.1.1 (단일 SSOT):
  ```python
  from app.models.job import JobStage

  STAGE_LABELS: dict[JobStage, str] = {
      JobStage.QUEUED:                    "분석 요청 접수",
      JobStage.FORMAT_CONVERSION:         "문서 형식 변환 중",
      JobStage.VALIDATE_POST_CONVERSION:  "변환 무결성 검증 중",
      JobStage.PARSING:                   "표·조항 구조 인식 중",
      JobStage.EXTRACTING:                "근로 조건 항목 추출 중",
      JobStage.CLASSIFYING:               "조항 토픽 분류 중",
      JobStage.RETRIEVING:                "표준조항·판례·업종 통계 매칭 중",
      JobStage.COMPARING:                 "표준·판례 대비 차이 해석 중",
      JobStage.ASSEMBLING:                "분석 리포트 정리 중",
      JobStage.DONE:                      "분석 완료",
  }

  assert set(STAGE_LABELS.keys()) == set(JobStage), "STAGE_LABELS drifted from JobStage enum"
  ```
- spec-10 §5.1.1 미주: server-side 박음 (한국어 hardcode 단일 환경, 클라 i18n 미도입). Trust & Authority 톤 — 법무 분석 어휘 우선
- spec-8 §3.3 의 `_enter_stage` 가 `STAGE_LABELS[stage]` lookup 으로 `StageEvent.stage_label` 채움. T3-04 는 lookup table 만 제공
- `JobStage` enum 자체는 `app.models.job.JobStage` (T0-06 이 정의, spec-10 §5.1.1 에 맞춰 갱신됨: `VALIDATE_POST_CONVERSION` 추가, `ERROR` 제거 — DECISIONS D-08)
