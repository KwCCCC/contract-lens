---
name: T1-05-upstage-errors
layer: 1
spec_refs: [spec-7 §5.1, spec-10 §9.4]
depends_on: [T1-04-upstage-client]
status: todo
---

# T1-05 — Upstage 예외 + error_code StrEnum + RFC 7807 매핑

**Goal:** `upstage/errors.py` — `NoClausesError`, `UpstageSchemaMismatch`, `UpstageQuotaError` 등 예외 + `ErrorCode` StrEnum 단일 위치 정의 + RFC 7807 ProblemDetails 매핑 함수.

## Files

- Create: `backend/src/app/upstage/errors.py`, `backend/tests/upstage/test_errors.py`

## Acceptance test

```python
# tests/upstage/test_errors.py
from app.upstage.errors import (
    ErrorCode, UpstageError, NoClausesError, UpstageSchemaMismatch,
    UpstageQuotaError, to_problem_details,
)

def test_error_code_is_str_enum():
    assert isinstance(ErrorCode.NO_CLAUSES, str)
    assert ErrorCode.NO_CLAUSES.value == 'no_clauses'

def test_no_clauses_error_carries_code():
    e = NoClausesError('계약서에 분석할 조항이 없습니다')
    assert e.code == ErrorCode.NO_CLAUSES

def test_schema_mismatch_carries_code():
    e = UpstageSchemaMismatch('Extract 응답 스키마 불일치')
    assert e.code == ErrorCode.SCHEMA_MISMATCH

def test_quota_error_carries_code():
    e = UpstageQuotaError('429 Rate Limit')
    assert e.code == ErrorCode.QUOTA_EXCEEDED

def test_rfc7807_mapping():
    e = NoClausesError('빈 계약서')
    pd = to_problem_details(e, status=422)
    assert pd['type']  # URI reference
    assert pd['title']
    assert pd['status'] == 422
    assert pd['detail'] == '빈 계약서'
    assert pd['code'] == 'no_clauses'

def test_error_codes_single_source():
    # spec-7 §5.1: error_code StrEnum 단일 위치
    codes = [c.value for c in ErrorCode]
    assert 'no_clauses' in codes
    assert 'schema_mismatch' in codes
    assert 'quota_exceeded' in codes
    assert len(codes) == len(set(codes))  # unique
```

## DoD

- [ ] G-1: 6 test 통과
- [ ] G-2: 각 예외의 __init__/__str__ 단위 test 통과
- [ ] G-3: mypy strict + ruff clean. `ErrorCode(StrEnum)` 사용 (Python 3.11+)
- [ ] G-4: spec-7 §5.1 의 error_code 표 ↔ ErrorCode enum 1:1, spec-10 §9.4 의 RFC 7807 필드 (`type/title/status/detail/code`) 매핑 함수 존재

## Implementation pointer

- spec-7 §5.1: 예외 계층 — `UpstageError` (base) → `NoClausesError` / `UpstageSchemaMismatch` / `UpstageQuotaError` / `UpstageNetworkError` / `UpstageTimeoutError`
- `class ErrorCode(StrEnum)`: 모든 도메인 error_code 의 *유일한 정의 위치*. Router/Service 어디서도 string literal 금지
- `class UpstageError(Exception)`: `code: ErrorCode` 필드 + `detail: str` 필드
- `to_problem_details(exc: UpstageError, *, status: int) -> dict[str, Any]`: RFC 7807 dict 반환 (`type=f'https://contract-magnifier.local/errors/{exc.code.value}'`, `title=human readable`, `status`, `detail=exc.detail`, `code=exc.code.value`)
- spec-10 §9.4: 라우터 ExceptionHandler 가 본 모듈의 `to_problem_details` 호출 (Layer 2 라우터에서 사용)
