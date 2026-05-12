---
name: T1-02-pii-mask
layer: 1
spec_refs: [spec-5 §5.3]
depends_on: [T1-01-pii-patterns]
status: todo
---

# T1-02 — pre_mask_for_external (tuple 반환)

**Goal:** `pii/masker.py` 의 `pre_mask_for_external(text: str) -> tuple[str, dict[str, str]]` — 10 regex 적용 → placeholder 치환 + 원본 매핑 dict 반환. spec-9 D-4 trigger 로 *tuple 반환 강제*.

## Files

- Create: `backend/src/app/pii/masker.py`, `backend/tests/pii/test_masker.py`

## Acceptance test

```python
# tests/pii/test_masker.py
from app.pii.masker import pre_mask_for_external

def test_returns_tuple():
    masked, mapping = pre_mask_for_external('홍길동 010-1234-5678')
    assert isinstance(masked, str)
    assert isinstance(mapping, dict)

def test_phone_replaced_with_placeholder():
    masked, mapping = pre_mask_for_external('연락처: 010-1234-5678')
    assert '010-1234-5678' not in masked
    assert any('PHONE' in k for k in mapping.keys())
    assert '010-1234-5678' in mapping.values()

def test_placeholder_format_is_deterministic():
    # placeholder = <PHONE_1>, <PHONE_2>, ... (카테고리별 일련번호)
    masked, mapping = pre_mask_for_external('010-1111-1111 그리고 010-2222-2222')
    assert '<PHONE_1>' in masked
    assert '<PHONE_2>' in masked
    assert mapping['<PHONE_1>'] == '010-1111-1111'
    assert mapping['<PHONE_2>'] == '010-2222-2222'

def test_no_pii_returns_original_and_empty_mapping():
    masked, mapping = pre_mask_for_external('계약 종료일은 2025-12-31 입니다')
    assert masked == '계약 종료일은 2025-12-31 입니다'
    assert mapping == {}

def test_multiple_categories():
    text = '홍길동 010-1234-5678 hong@example.com 900101-1234567'
    masked, mapping = pre_mask_for_external(text)
    keys = set(mapping.keys())
    assert any('PHONE' in k for k in keys)
    assert any('EMAIL' in k for k in keys)
    assert any('RRN' in k for k in keys)
    assert any('NAME' in k for k in keys)
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: round-trip 테스트 — placeholder 치환 후 mapping 으로 복원 시 원본과 동일
- [ ] G-3: mypy strict + ruff clean. 반환 타입 = `tuple[str, dict[str, str]]` 명시
- [ ] G-4: spec-5 §5.3 시그니처 게이트 — 함수 시그니처 정확히 `def pre_mask_for_external(text: str) -> tuple[str, dict[str, str]]`

## Implementation pointer

- spec-5 §5.3: 반환 시그니처는 *tuple* 강제. 단일 반환과 호환 끊김 — spec-9 D-4 의 명시적 결정
- placeholder 결정 룰: `<{CATEGORY}_{n}>` 형식 (CATEGORY = PHONE/EMAIL/NAME/RRN/CARD/ACCOUNT/ADDRESS/ROAD_ADDRESS/BIZ_NUMBER/PASSPORT, n = 1-based 일련번호)
- 동일 원본 값이 여러 번 등장하면 동일 placeholder 재사용 (mapping 의 inverse lookup 으로 dedup)
- 10 regex 적용 순서는 length-DESC (가장 긴 패턴 먼저) — overlap 방지
- patterns 모듈 import 는 `from app.pii.patterns import *` 금지, 명시적 import
