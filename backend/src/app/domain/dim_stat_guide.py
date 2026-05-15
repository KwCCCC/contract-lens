from __future__ import annotations

from typing import TypedDict


class DimStatGuide(TypedDict):
    primary_key: str
    label: str
    unit: str
    narrative_type: str  # "distribution" | "prevalence" | "risk"


DIM_STAT_GUIDE: dict[str, DimStatGuide] = {
    "wage_weekly_rest": {
        "primary_key": "hourly_krw",
        "label": "최저시급",
        "unit": "원",
        "narrative_type": "distribution",
    },
    "annual_leave": {
        "primary_key": "avg_used_days",
        "label": "연차 사용일수 평균",
        "unit": "일",
        "narrative_type": "distribution",
    },
    "contract_period": {
        "primary_key": "fixed_term_ratio_pct",
        "label": "기간제 근로자 비율",
        "unit": "%",
        "narrative_type": "prevalence",
    },
    "social_insurance": {
        "primary_key": "workplace_general_thousands",
        "label": "직장가입자 수",
        "unit": "천명",
        "narrative_type": "prevalence",
    },
    "severance_pay": {
        "primary_key": "total_assets_trillion_krw",
        "label": "퇴직연금 적립금",
        "unit": "조원",
        "narrative_type": "prevalence",
    },
    "dismissal": {
        "primary_key": "affected_workers",
        "label": "임금체불 피해 근로자",
        "unit": "명",
        "narrative_type": "risk",
    },
    "probation": {
        "primary_key": "median_days",
        "label": "수습기간 중앙값",
        "unit": "일",
        "narrative_type": "distribution",
    },
    "penalty_predetermined": {
        "primary_key": "nullified_pct",
        "label": "법원 무효 판정률",
        "unit": "%",
        "narrative_type": "risk",
    },
    "non_compete": {
        "primary_key": "agreement_pct",
        "label": "경업금지 약정 채택률",
        "unit": "%",
        "narrative_type": "prevalence",
    },
    "overtime_premium": {
        "primary_key": "hourly_krw",
        "label": "연장근로 평균 시급",
        "unit": "원",
        "narrative_type": "distribution",
    },
}


def get_guide(dim: str) -> DimStatGuide | None:
    return DIM_STAT_GUIDE.get(dim)
