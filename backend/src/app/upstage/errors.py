from enum import StrEnum
from typing import Any


class ErrorCode(StrEnum):
    NO_CLAUSES = "no_clauses"
    SCHEMA_MISMATCH = "schema_mismatch"
    QUOTA_EXCEEDED = "quota_exceeded"
    NETWORK_ERROR = "upstage_network_error"
    TIMEOUT = "upstage_timeout"
    BAD_REQUEST = "upstage_bad_request"
    AUTH_ERROR = "upstage_auth_error"
    CREDIT_EXHAUSTED = "upstage_credit_exhausted"
    ANALYSIS_NO_CLAUSES = "analysis_no_clauses"
    VALIDATION_ERROR = "validation_error"
    UNSUPPORTED_FORMAT = "unsupported_format"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    GONE = "gone"
    TOO_EARLY = "too_early"
    INTERNAL_ERROR = "internal_error"


_TITLES: dict[ErrorCode, str] = {
    ErrorCode.NO_CLAUSES: "분석 가능한 조항이 없습니다",
    ErrorCode.SCHEMA_MISMATCH: "Upstage 응답 스키마 불일치",
    ErrorCode.QUOTA_EXCEEDED: "Upstage 호출 한도 초과",
    ErrorCode.NETWORK_ERROR: "Upstage 네트워크 오류",
    ErrorCode.TIMEOUT: "Upstage 응답 시간 초과",
    ErrorCode.BAD_REQUEST: "Upstage 잘못된 요청",
    ErrorCode.AUTH_ERROR: "Upstage 인증 오류",
    ErrorCode.CREDIT_EXHAUSTED: "Upstage 크레딧 소진",
    ErrorCode.ANALYSIS_NO_CLAUSES: "분석 가능한 조항을 찾지 못했습니다",
    ErrorCode.VALIDATION_ERROR: "요청이 올바르지 않습니다",
    ErrorCode.UNSUPPORTED_FORMAT: "지원하지 않는 파일 형식입니다",
    ErrorCode.NOT_FOUND: "찾을 수 없습니다",
    ErrorCode.CONFLICT: "이미 종료된 분석입니다",
    ErrorCode.GONE: "분석 결과가 없습니다",
    ErrorCode.TOO_EARLY: "분석이 진행 중입니다",
    ErrorCode.INTERNAL_ERROR: "내부 오류",
}


class UpstageError(Exception):
    code: ErrorCode = ErrorCode.NETWORK_ERROR

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class NoClausesError(UpstageError):
    code = ErrorCode.NO_CLAUSES


class UpstageSchemaMismatch(UpstageError):
    code = ErrorCode.SCHEMA_MISMATCH


class UpstageQuotaError(UpstageError):
    code = ErrorCode.QUOTA_EXCEEDED


class UpstageNetworkError(UpstageError):
    code = ErrorCode.NETWORK_ERROR


class UpstageTimeoutError(UpstageError):
    code = ErrorCode.TIMEOUT


def to_problem_details(exc: UpstageError, *, status: int) -> dict[str, Any]:
    return {
        "type": f"https://contract-magnifier.local/errors/{exc.code.value}",
        "title": _TITLES.get(exc.code, exc.code.value),
        "status": status,
        "detail": exc.detail,
        "code": exc.code.value,
    }
