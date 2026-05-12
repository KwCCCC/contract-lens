---
name: T1-03-pii-walker
layer: 1
spec_refs: [spec-5 §5.4.3, spec-9 D-5]
depends_on: [T1-02-pii-mask]
status: todo
---

# T1-03 — PII walker restore_for_live (6 필드)

**Goal:** `pii/walker.py` 의 `restore_for_live(clean_report: dict, parties: dict[str, str]) -> dict` — clean_report 의 6 필드 (paragraphs.text / marks.text / comparison cells display_text / commentary / summary + 1 추가 필드) 를 walker 로 traverse 하여 placeholder → 실제 값 복원.

## Files

- Create: `backend/src/app/pii/walker.py`, `backend/src/app/pii/audit.py`, `backend/tests/pii/test_walker.py`

## Acceptance test

```python
# tests/pii/test_walker.py
from app.pii.walker import restore_for_live

def test_walker_restores_paragraph_text():
    clean = {
        'paragraphs': [{'text': '임차인 <NAME_1> 의 보증금'}],
        'marks': [],
        'comparison': {'rows': []},
        'commentary': [],
        'summary': '',
    }
    parties = {'<NAME_1>': '홍길동'}
    live = restore_for_live(clean, parties)
    assert live['paragraphs'][0]['text'] == '임차인 홍길동 의 보증금'

def test_walker_restores_marks_text():
    clean = {
        'paragraphs': [],
        'marks': [{'text': '연락처: <PHONE_1>'}],
        'comparison': {'rows': []},
        'commentary': [],
        'summary': '',
    }
    parties = {'<PHONE_1>': '010-1234-5678'}
    live = restore_for_live(clean, parties)
    assert live['marks'][0]['text'] == '연락처: 010-1234-5678'

def test_walker_restores_comparison_cells():
    clean = {
        'paragraphs': [],
        'marks': [],
        'comparison': {'rows': [{'cells': [{'display_text': '<NAME_1> 서명'}]}]},
        'commentary': [],
        'summary': '',
    }
    parties = {'<NAME_1>': '홍길동'}
    live = restore_for_live(clean, parties)
    assert live['comparison']['rows'][0]['cells'][0]['display_text'] == '홍길동 서명'

def test_walker_restores_summary():
    clean = {'paragraphs': [], 'marks': [], 'comparison': {'rows': []},
             'commentary': [], 'summary': '<NAME_1> 계약 요약'}
    live = restore_for_live(clean, {'<NAME_1>': '김철수'})
    assert live['summary'] == '김철수 계약 요약'

def test_round_trip_six_fields_identity():
    # spec-9 D-5: 6 필드 walker round-trip 원본 동일성
    from app.pii.masker import pre_mask_for_external
    original_text = '임차인 홍길동 010-1234-5678 hong@example.com'
    masked, mapping = pre_mask_for_external(original_text)
    clean = {
        'paragraphs': [{'text': masked}],
        'marks': [{'text': masked}],
        'comparison': {'rows': [{'cells': [{'display_text': masked}]}]},
        'commentary': [{'body': masked}],
        'summary': masked,
    }
    live = restore_for_live(clean, mapping)
    assert live['paragraphs'][0]['text'] == original_text
    assert live['summary'] == original_text
```

## DoD

- [ ] G-1: 5 test 통과 (round-trip 포함)
- [ ] G-2: 빈 dict / 누락 필드에 KeyError 없이 동작 (defensive default 빈 list)
- [ ] G-3: mypy strict + ruff clean. 반환 타입 `dict[str, Any]`
- [ ] G-4: spec-5 §5.4.3 6 필드 매트릭스 — 6개 필드 모두 walker 적용 확인 (test 함수가 각 필드 cover)

## Implementation pointer

- spec-5 §5.4.3 6 필드: `paragraphs[].text`, `marks[].text`, `comparison.rows[].cells[].display_text`, `commentary[].body`, `summary`, + 추가 1 (예: `risk_list[].card.evidence` 또는 `narrative.lines[]`)
- traversal = 재귀 walker. placeholder 패턴 `<[A-Z_]+_\d+>` 매칭 → mapping lookup → 치환
- `parties` mapping 은 T1-02 의 `pre_mask_for_external` 가 반환한 dict 와 동일 형식
- 누락된 placeholder 는 그대로 두기 (raise 금지) — spec-5 §5.4.3 정책
- `audit.py`: `consent_acknowledged_at` helper — `parties` 사용 시점에 audit log 기록 (자세한 로깅은 Layer 2)
