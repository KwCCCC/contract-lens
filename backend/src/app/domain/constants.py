from typing import TypedDict


class DimensionMeta(TypedDict):
    label_ko: str
    risk_critical: bool


DIMENSION_META: dict[str, DimensionMeta] = {
    "wage_weekly_rest": {"label_ko": "임금·주휴수당", "risk_critical": False},
    "annual_leave": {"label_ko": "연차유급휴가", "risk_critical": False},
    "probation": {"label_ko": "수습기간", "risk_critical": False},
    "penalty_predetermined": {"label_ko": "위약금·손해배상 예정", "risk_critical": True},
    "dismissal": {"label_ko": "해고예고·해고사유", "risk_critical": True},
    "contract_period": {"label_ko": "계약기간·갱신", "risk_critical": False},
    "non_compete": {"label_ko": "경업금지", "risk_critical": True},
    "overtime_premium": {"label_ko": "가산수당 (연장/야간/휴일)", "risk_critical": False},
    "social_insurance": {"label_ko": "4대보험", "risk_critical": False},
    "severance_pay": {"label_ko": "퇴직금", "risk_critical": False},
}

RISK_CRITICAL_KEYS: frozenset[str] = frozenset(
    {"penalty_predetermined", "dismissal", "non_compete"}
)

assert set(DIMENSION_META) >= RISK_CRITICAL_KEYS
