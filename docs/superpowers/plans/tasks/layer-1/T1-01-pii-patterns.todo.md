---
name: T1-01-pii-patterns
layer: 1
spec_refs: [spec-5 §3]
depends_on: []
status: todo
---

# T1-01 — PII 10 regex 패턴

**Goal:** `pii/patterns.py` 에 spec-5 §3 의 10 regex (이름/전화/이메일/주민번호/카드/계좌 ≥10자리/주소/도로명/사업자번호 + ACCOUNT 강건 형태) 정확히 10개 + false-positive 차단 unit test 14건 (계약일자 / 우편번호 / 직원번호 / 금액 4건 포함).

## Files

- Create: `backend/src/app/pii/__init__.py`, `backend/src/app/pii/patterns.py`, `backend/tests/pii/__init__.py`, `backend/tests/pii/test_patterns.py`

## Acceptance test

```python
# tests/pii/test_patterns.py
import re
from app.pii import patterns as P

def test_exactly_10_patterns():
    # spec-5 §3: 정확히 10 regex
    names = [n for n in dir(P) if n.endswith('_PATTERN') and not n.startswith('_')]
    assert len(names) == 10, names

def test_phone_match():
    assert P.PHONE_PATTERN.search('010-1234-5678')
    assert P.PHONE_PATTERN.search('02-555-1234')

def test_email_match():
    assert P.EMAIL_PATTERN.search('foo.bar@example.co.kr')

def test_rrn_match():
    assert P.RRN_PATTERN.search('900101-1234567')

def test_card_match():
    assert P.CARD_PATTERN.search('4111-1111-1111-1111')

def test_account_min_10_digits():
    # spec-5 §3: ACCOUNT ≥ 10자리
    assert P.ACCOUNT_PATTERN.search('1002-123-456789')
    assert not P.ACCOUNT_PATTERN.search('12-345')   # 너무 짧음

def test_biz_number_match():
    assert P.BIZ_NUMBER_PATTERN.search('123-45-67890')

def test_false_positive_contract_date():
    # 계약일자 (2025-04-29) 는 PII 아님
    assert not P.RRN_PATTERN.search('2025-04-29 체결')
    assert not P.PHONE_PATTERN.search('2025-04-29')

def test_false_positive_postcode():
    # 우편번호 5자리는 ACCOUNT/CARD 아님
    assert not P.ACCOUNT_PATTERN.search('우편번호 06236')
    assert not P.CARD_PATTERN.search('우편번호 06236')

def test_false_positive_employee_id():
    # 직원번호 EMP-2024-001 은 PII 아님
    assert not P.RRN_PATTERN.search('EMP-2024-001')
    assert not P.BIZ_NUMBER_PATTERN.search('EMP-2024-001')

def test_false_positive_amount():
    # 금액 '1,000,000원' 은 ACCOUNT/CARD 아님
    assert not P.ACCOUNT_PATTERN.search('급여 1,000,000원')
    assert not P.CARD_PATTERN.search('급여 1,000,000원')

def test_name_pattern_korean():
    assert P.NAME_PATTERN.search('홍길동')

def test_address_pattern():
    assert P.ADDRESS_PATTERN.search('서울특별시 강남구 테헤란로 123')

def test_road_address_pattern():
    assert P.ROAD_ADDRESS_PATTERN.search('테헤란로 152')
```

## DoD

- [ ] G-1: 14 test 모두 통과
- [ ] G-2: N/A (patterns 자체가 unit)
- [ ] G-3: mypy strict + ruff clean. 각 regex 는 `re.Pattern[str]` 어노테이션
- [ ] G-4: `grep -c "^[A-Z_]*_PATTERN\s*=" patterns.py` == 10 (spec-5 §3 게이트)

## Implementation pointer

- spec-5 §3: 10 PII 카테고리 — `NAME_PATTERN`, `PHONE_PATTERN`, `EMAIL_PATTERN`, `RRN_PATTERN`, `CARD_PATTERN`, `ACCOUNT_PATTERN`, `ADDRESS_PATTERN`, `ROAD_ADDRESS_PATTERN`, `BIZ_NUMBER_PATTERN`, `PASSPORT_PATTERN` (또는 면허증 등 10번째 카테고리)
- ACCOUNT 강건: 최소 10자리 숫자, hyphen 허용, false positive 차단을 위해 단어 경계 `\b` 적용
- 사업자번호: `\d{3}-\d{2}-\d{5}` 형식
- 모든 regex 는 `re.compile(..., re.UNICODE)`
- false positive 차단: 계약일자 (`YYYY-MM-DD`) 는 RRN 과 충돌 — RRN 은 6자리 `\d{6}-[1-4]\d{6}` 로 분명히 구분
