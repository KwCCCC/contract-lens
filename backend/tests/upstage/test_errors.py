from app.upstage.errors import (
    ErrorCode,
    NoClausesError,
    UpstageError,
    UpstageNetworkError,
    UpstageQuotaError,
    UpstageSchemaMismatch,
    UpstageTimeoutError,
    to_problem_details,
)


def test_error_code_is_str_enum() -> None:
    assert isinstance(ErrorCode.NO_CLAUSES, str)
    assert ErrorCode.NO_CLAUSES.value == "no_clauses"


def test_no_clauses_error_carries_code() -> None:
    e = NoClausesError("계약서에 분석할 조항이 없습니다")
    assert e.code == ErrorCode.NO_CLAUSES
    assert e.detail == "계약서에 분석할 조항이 없습니다"


def test_schema_mismatch_carries_code() -> None:
    e = UpstageSchemaMismatch("Extract 응답 스키마 불일치")
    assert e.code == ErrorCode.SCHEMA_MISMATCH


def test_quota_error_carries_code() -> None:
    e = UpstageQuotaError("429 Rate Limit")
    assert e.code == ErrorCode.QUOTA_EXCEEDED


def test_network_and_timeout_codes() -> None:
    assert UpstageNetworkError("conn reset").code == ErrorCode.NETWORK_ERROR
    assert UpstageTimeoutError("30s exceeded").code == ErrorCode.TIMEOUT


def test_base_upstage_error_is_exception() -> None:
    e = UpstageError("base")
    assert isinstance(e, Exception)
    assert str(e) == "base"


def test_rfc7807_mapping() -> None:
    e = NoClausesError("빈 계약서")
    pd = to_problem_details(e, status=422)
    assert pd["type"]
    assert pd["title"]
    assert pd["status"] == 422
    assert pd["detail"] == "빈 계약서"
    assert pd["code"] == "no_clauses"


def test_error_codes_single_source() -> None:
    codes = [c.value for c in ErrorCode]
    assert "no_clauses" in codes
    assert "schema_mismatch" in codes
    assert "quota_exceeded" in codes
    assert len(codes) == len(set(codes))
