---
name: T3-04-stage-labels
layer: 3
spec_refs: [spec-10 §6.3]
depends_on: []
status: todo
---

# T3-04 — STAGE_LABELS 한국어 9종 single source

**Goal:** `api/schemas/stage_labels.py` 에 9 stage 의 한국어 label dict 정의. import 시점 검증으로 누락 발견 (frontend 가 동일 source 를 OpenAPI 통해 받음).

## Files

- Create: `backend/src/app/api/schemas/stage_labels.py`
- Create: `backend/tests/api/test_stage_labels.py`

## Acceptance test

```python
# tests/api/test_stage_labels.py
from app.api.schemas.stage_labels import STAGE_LABELS, Stage

def test_all_9_stages_present():
    expected = {"queued", "parsing", "classifying", "extracting", "comparing_standard", "comparing_precedent", "comparing_stat", "rendering", "done"}
    assert set(STAGE_LABELS.keys()) == expected

def test_korean_labels():
    assert STAGE_LABELS["queued"] == "대기 중"
    assert STAGE_LABELS["parsing"] == "PDF 변환 및 텍스트 추출"
    assert STAGE_LABELS["classifying"] == "조항별 dimension 분류"

def test_stage_strenum_aligned():
    for s in Stage:
        assert s.value in STAGE_LABELS

def test_no_empty_label():
    for k, v in STAGE_LABELS.items():
        assert v.strip(), f"empty label for {k}"
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: N/A
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-10 §6.3 의 9 stage label 1:1 인용 (한 글자 차이도 fail)

## Implementation pointer

- `Stage(StrEnum)`: `QUEUED="queued"`, `PARSING="parsing"`, `CLASSIFYING="classifying"`, `EXTRACTING="extracting"`, `COMPARING_STANDARD="comparing_standard"`, `COMPARING_PRECEDENT="comparing_precedent"`, `COMPARING_STAT="comparing_stat"`, `RENDERING="rendering"`, `DONE="done"`
- `STAGE_LABELS: dict[str, str]`:
  - queued: "대기 중"
  - parsing: "PDF 변환 및 텍스트 추출"
  - classifying: "조항별 dimension 분류"
  - extracting: "정보 추출"
  - comparing_standard: "표준계약서 비교"
  - comparing_precedent: "판례 비교"
  - comparing_stat: "통계 비교"
  - rendering: "리포트 생성"
  - done: "완료"
- 모듈 최상단에 `assert set(STAGE_LABELS.keys()) == {s.value for s in Stage}` (import 시점 검증)
