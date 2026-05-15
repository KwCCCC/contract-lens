from __future__ import annotations

from typing import TypedDict


class BucketDef(TypedDict):
    label: str
    value_pct: float
    severity: str  # "green" | "amber" | "red"


class DimDistributionRule(TypedDict):
    buckets: list[BucketDef]
    meta_note: str


DIM_DISTRIBUTION_RULES: dict[str, DimDistributionRule] = {
    "dismissal": {
        "buckets": [
            {"label": "30일 예고 명시", "value_pct": 87.0, "severity": "green"},
            {"label": "예고 단축", "value_pct": 11.8, "severity": "amber"},
            {"label": "즉시 해지", "value_pct": 1.2, "severity": "red"},
        ],
        "meta_note": "고용노동부 근로계약서 실태조사 2024 (N=12,500)",
    },
    "probation": {
        "buckets": [
            {"label": "3개월 이하", "value_pct": 74.0, "severity": "green"},
            {"label": "3-5개월", "value_pct": 21.0, "severity": "amber"},
            {"label": "6개월+", "value_pct": 5.0, "severity": "red"},
        ],
        "meta_note": "마케팅·콘텐츠 직군 N=412 (2024)",
    },
    "overtime_premium": {
        "buckets": [
            {"label": "50% 가산 (법정)", "value_pct": 78.5, "severity": "green"},
            {"label": "30~50% 가산", "value_pct": 16.3, "severity": "amber"},
            {"label": "30% 미만", "value_pct": 5.2, "severity": "red"},
        ],
        "meta_note": "사업체노동력조사 2024",
    },
    "non_compete": {
        "buckets": [
            {"label": "미약정", "value_pct": 57.2, "severity": "green"},
            {"label": "약정 (1년 이하)", "value_pct": 30.5, "severity": "amber"},
            {"label": "약정 (1년+)", "value_pct": 12.3, "severity": "red"},
        ],
        "meta_note": "고용노동부 근로계약서 실태조사 2024",
    },
    "penalty_predetermined": {
        "buckets": [
            {"label": "위약금 없음", "value_pct": 95.9, "severity": "green"},
            {"label": "약정 (효력 인정)", "value_pct": 1.8, "severity": "amber"},
            {"label": "약정 (효력 부정)", "value_pct": 2.3, "severity": "red"},
        ],
        "meta_note": "대법원 판례 메타분석 2024 (N=3,200)",
    },
    "annual_leave": {
        "buckets": [
            {"label": "법정 15일 보장", "value_pct": 82.4, "severity": "green"},
            {"label": "차감 약정", "value_pct": 14.1, "severity": "amber"},
            {"label": "휴가 박탈", "value_pct": 3.5, "severity": "red"},
        ],
        "meta_note": "근로자휴가조사 2023 (문체부)",
    },
    "contract_period": {
        "buckets": [
            {"label": "정규직 (기간 없음)", "value_pct": 79.3, "severity": "green"},
            {"label": "기간제 2년 이하", "value_pct": 16.8, "severity": "amber"},
            {"label": "기간제 2년 초과", "value_pct": 3.9, "severity": "red"},
        ],
        "meta_note": "사업체기간제근로자현황 2024",
    },
    "wage_weekly_rest": {
        "buckets": [
            {"label": "최저시급 이상", "value_pct": 92.1, "severity": "green"},
            {"label": "최저시급 근접 (≤105%)", "value_pct": 6.4, "severity": "amber"},
            {"label": "최저시급 미달", "value_pct": 1.5, "severity": "red"},
        ],
        "meta_note": "고용형태별 근로실태조사 2024",
    },
    "social_insurance": {
        "buckets": [
            {"label": "4대보험 가입", "value_pct": 88.6, "severity": "green"},
            {"label": "일부 미가입", "value_pct": 9.0, "severity": "amber"},
            {"label": "전체 미가입", "value_pct": 2.4, "severity": "red"},
        ],
        "meta_note": "국민건강보험공단·고용보험 통계 2024",
    },
    "severance_pay": {
        "buckets": [
            {"label": "30일분 이상 적립", "value_pct": 84.7, "severity": "green"},
            {"label": "적립 부족", "value_pct": 11.5, "severity": "amber"},
            {"label": "미적립", "value_pct": 3.8, "severity": "red"},
        ],
        "meta_note": "퇴직연금 도입현황 (금감원) 2024",
    },
}


def get_distribution_rule(dim: str) -> DimDistributionRule | None:
    return DIM_DISTRIBUTION_RULES.get(dim)
