from enum import StrEnum
from typing import Any


class ContractType(StrEnum):
    LABOR_REGULAR = "labor_regular"
    LABOR_FIXED_TERM = "labor_fixed_term"
    LABOR_PART_TIME = "labor_part_time"


_COMMON_PROPERTIES: dict[str, dict[str, Any]] = {
    "employer_name": {"type": "string", "description": "사용자(고용주) 이름"},
    "employee_name": {"type": "string", "description": "근로자 이름"},
    "contract_date": {"type": "string", "description": "계약 체결일 (YYYY-MM-DD)"},
}

_REGULAR_EXTRA: dict[str, dict[str, Any]] = {
    "monthly_salary": {"type": "string", "description": "월급여 (원)"},
    "working_hours": {"type": "string", "description": "1주 소정근로시간"},
    "weekly_holiday": {"type": "string", "description": "주휴일"},
    "probation_period": {"type": "string", "description": "수습 기간 (개월)"},
}

_FIXED_TERM_EXTRA: dict[str, dict[str, Any]] = {
    **_REGULAR_EXTRA,
    "contract_period_start": {"type": "string", "description": "계약 시작일"},
    "contract_period_end": {"type": "string", "description": "계약 종료일"},
    "renewal_clause": {"type": "string", "description": "갱신 조항"},
}

_PART_TIME_EXTRA: dict[str, dict[str, Any]] = {
    "weekly_hours": {"type": "string", "description": "1주 소정근로시간"},
    "hourly_wage": {"type": "string", "description": "시급 (원)"},
    "weekly_holiday": {"type": "string", "description": "주휴일"},
}


def build_extract_schema(contract_type: ContractType) -> dict[str, Any]:
    if contract_type is ContractType.LABOR_REGULAR:
        extra = _REGULAR_EXTRA
    elif contract_type is ContractType.LABOR_FIXED_TERM:
        extra = _FIXED_TERM_EXTRA
    else:
        extra = _PART_TIME_EXTRA

    return {
        "type": "object",
        "properties": {**_COMMON_PROPERTIES, **extra},
        "required": ["employer_name", "employee_name"],
    }
