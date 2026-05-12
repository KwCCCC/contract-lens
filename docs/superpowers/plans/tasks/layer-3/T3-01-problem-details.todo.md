---
name: T3-01-problem-details
layer: 3
spec_refs: [spec-10 D-3, spec-10 §9.4]
depends_on: [T1-05-upstage-errors]
status: todo
---

# T3-01 — ProblemDetails Pydantic + code 확장 필드

**Goal:** RFC 7807 ProblemDetails Pydantic 모델 정의. `code` 확장 필드는 spec-7 의 `app/upstage/errors.py` StrEnum (T1-05) 을 single source 로 재사용 — 본 모듈은 import 만 하고 재정의 금지.

## Files

- Create: `backend/src/app/api/schemas/__init__.py`, `backend/src/app/api/schemas/problem_details.py`
- Create: `backend/tests/api/test_problem_details.py`

## Acceptance test

```python
# tests/api/test_problem_details.py
from app.api.schemas.problem_details import ProblemDetails
from app.upstage.errors import ErrorCode

def test_problem_details_minimal():
    pd = ProblemDetails(
        type="about:blank",
        title="Upstage quota exceeded",
        status=503,
        code=ErrorCode.UPSTAGE_QUOTA,
    )
    assert pd.status == 503
    assert pd.code == "upstage_quota"

def test_problem_details_optional_fields():
    pd = ProblemDetails(title="x", status=400, code=ErrorCode.ANALYSIS_NO_CLAUSES, detail="no clauses found", instance="/api/v1/jobs/abc")
    assert pd.detail == "no clauses found"
    assert pd.instance == "/api/v1/jobs/abc"

def test_extra_forbid():
    import pytest
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        ProblemDetails(title="x", status=400, code=ErrorCode.ANALYSIS_NO_CLAUSES, foo="bar")  # type: ignore[call-arg]

def test_dump_content_type_hint():
    # RFC 7807 권장 Content-Type 은 exception_handler 가 부착, 본 모델은 shape 만 보장
    pd = ProblemDetails(title="x", status=400, code=ErrorCode.ANALYSIS_NO_CLAUSES)
    js = pd.model_dump(exclude_none=True)
    assert set(js.keys()) >= {"title", "status", "code"}
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: N/A
- [ ] G-3: mypy strict + ruff clean. ErrorCode 는 import 만 (재정의 검출 시 fail)
- [ ] G-4: `grep -E "class\s+ErrorCode" src/app/api/schemas/problem_details.py` 0 hits (single source 보장)

## Implementation pointer

- spec-10 D-3: ProblemDetails 필드 = `type` (default "about:blank") + `title` + `status` + `detail?` + `instance?` + `code` (확장)
- spec-10 §9.4: `code` 의 enum = T1-05 의 `ErrorCode` StrEnum 재사용
- `model_config = ConfigDict(extra="forbid")`
- 모든 필드 명시 타입 (`type: str = "about:blank"` / `title: str` / `status: int` / `detail: str | None = None` / `instance: str | None = None` / `code: ErrorCode`)
