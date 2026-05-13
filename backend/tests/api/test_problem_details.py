from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.api.schemas.problem_details import ProblemDetails
from app.upstage.errors import ErrorCode


def test_problem_details_minimal() -> None:
    pd = ProblemDetails(
        type="about:blank",
        title="Upstage quota exceeded",
        status=503,
        code=ErrorCode.QUOTA_EXCEEDED,
    )
    assert pd.status == 503
    assert pd.code == "quota_exceeded"


def test_problem_details_optional_fields() -> None:
    pd = ProblemDetails(
        title="x",
        status=400,
        code=ErrorCode.NO_CLAUSES,
        detail="no clauses found",
        instance="/api/v1/jobs/abc",
    )
    assert pd.detail == "no clauses found"
    assert pd.instance == "/api/v1/jobs/abc"


def test_extra_forbid() -> None:
    with pytest.raises(ValidationError):
        ProblemDetails(
            title="x",
            status=400,
            code=ErrorCode.NO_CLAUSES,
            foo="bar",  # type: ignore[call-arg]
        )


def test_dump_content_type_hint() -> None:
    pd = ProblemDetails(title="x", status=400, code=ErrorCode.NO_CLAUSES)
    js = pd.model_dump(exclude_none=True)
    assert set(js.keys()) >= {"title", "status", "code"}
