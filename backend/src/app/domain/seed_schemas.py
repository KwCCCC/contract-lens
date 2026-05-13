from datetime import date
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, field_validator

from app.domain.constants import DIMENSION_META


class SeedValidationError(Exception):
    pass


_DIMENSION_ALIASES: dict[str, str] = {"wage": "wage_weekly_rest"}
_ALLOWED_DIMENSION_KEYS: frozenset[str] = frozenset(DIMENSION_META) | frozenset(
    _DIMENSION_ALIASES
)
_ALLOWED_SOURCE_SUFFIXES: tuple[str, ...] = (".go.kr", ".or.kr")


def _validate_source_url(v: str) -> str:
    if not isinstance(v, str) or not v:
        raise SeedValidationError(f"source URL 누락: {v!r}")
    try:
        parsed = urlparse(v)
    except Exception as exc:
        raise SeedValidationError(f"source URL 파싱 실패: {v!r}") from exc
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise SeedValidationError(f"source URL 스킴/호스트 오류: {v!r}")
    host = parsed.hostname.lower()
    if not any(host.endswith(suffix) for suffix in _ALLOWED_SOURCE_SUFFIXES):
        raise SeedValidationError(
            f"source URL must end with .go.kr or .or.kr: {v!r}"
        )
    return v


def _validate_dimension_key(v: str) -> str:
    if v not in _ALLOWED_DIMENSION_KEYS:
        raise SeedValidationError(f"unknown dimension_key: {v!r}")
    return v


ContractTypeLiteral = Literal["labor_regular", "labor_fixed_term", "labor_part_time"]


class StandardSeed(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    base_id: str
    contract_type: ContractTypeLiteral
    dimension_keys: list[str]
    title: str
    text: str
    source: str

    @field_validator("dimension_keys")
    @classmethod
    def _check_dimensions(cls, v: list[str]) -> list[str]:
        if not v:
            raise SeedValidationError("dimension_keys 가 비어 있습니다")
        for key in v:
            _validate_dimension_key(key)
        return v

    @field_validator("source")
    @classmethod
    def _check_source(cls, v: str) -> str:
        return _validate_source_url(v)


class CaseSeed(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    dimension_key: str
    court: str
    decided_at: date
    case_no: str
    summary: str
    source: str

    @field_validator("dimension_key")
    @classmethod
    def _check_dimension(cls, v: str) -> str:
        return _validate_dimension_key(v)

    @field_validator("source")
    @classmethod
    def _check_source(cls, v: str) -> str:
        return _validate_source_url(v)


class StatSeed(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    dimension_key: str
    industry: str
    year: int
    value: dict[str, Any]
    source: str

    @field_validator("dimension_key")
    @classmethod
    def _check_dimension(cls, v: str) -> str:
        return _validate_dimension_key(v)

    @field_validator("source")
    @classmethod
    def _check_source(cls, v: str) -> str:
        return _validate_source_url(v)
