"""통계 수집 — 가용 6 dim 의 dataset URL 카탈로그.

본 스크립트는 dataset 메타 (URL·dim·dataset 이름) 만 제공.
실제 수치 추출은 Claude sub-agent 가 WebFetch 로 수행 (PROMPTS.md 참조).

사용:
    python -m scripts.seed_collect.fetch_stats > backend/seed/_raw/stat_catalog.json
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from typing import TypedDict


@dataclass
class StatDataset:
    dimension_key: str
    name: str
    url: str
    note: str = ""


class CatalogOutput(TypedDict):
    available: list[dict[str, str]]
    absent_dims: list[str]
    absent_reason: dict[str, str]


CATALOG: tuple[StatDataset, ...] = (
    StatDataset(
        dimension_key="wage_weekly_rest",
        name="고용형태별근로실태조사",
        url="https://laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do?bbsId=LSS106&bbsSn=1295",
    ),
    StatDataset(
        dimension_key="wage_weekly_rest",
        name="최저임금 결정 고시",
        url="https://www.moel.go.kr/policy/policyinfo/wage/list2.do",
    ),
    StatDataset(
        dimension_key="wage_weekly_rest",
        name="시간당 임금 (KOSIS)",
        url="https://kosis.go.kr/statHtml/statHtml.do?orgId=118&tblId=DT_118N_PAY42",
    ),
    StatDataset(
        dimension_key="annual_leave",
        name="근로자휴가조사",
        url="https://www.mcst.go.kr/site/s_policy/dept/deptView.jsp?pSeq=2061&pDataCD=0417000000&pType=02",
    ),
    StatDataset(
        dimension_key="annual_leave",
        name="근로자휴가조사 (KOSIS)",
        url="https://kosis.go.kr/statHtml/statHtml.do?orgId=113&tblId=DT_113_STBL_1023931",
    ),
    StatDataset(
        dimension_key="contract_period",
        name="사업체기간제근로자현황조사",
        url="https://laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do?bbsId=LSS106&bbsSn=1296",
    ),
    StatDataset(
        dimension_key="contract_period",
        name="경제활동인구조사 부가조사 (KOSIS)",
        url="https://kosis.go.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1ES4S03",
    ),
    StatDataset(
        dimension_key="social_insurance",
        name="고용보험 피보험자",
        url="https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1506",
    ),
    StatDataset(
        dimension_key="social_insurance",
        name="국민연금 가입자 (NPS)",
        url="https://www.nps.or.kr/jsppage/info/easy/easy_04_01.jsp",
    ),
    StatDataset(
        dimension_key="social_insurance",
        name="건강보험 가입자",
        url="https://www.nhis.or.kr/nhis/together/wbhaea01700m01.do",
    ),
    StatDataset(
        dimension_key="severance_pay",
        name="퇴직연금 도입현황",
        url="https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1769",
    ),
    StatDataset(
        dimension_key="severance_pay",
        name="임금체불 통계 (퇴직금 포함)",
        url="https://labor.moel.go.kr/arrstat/arrstat_list.do",
    ),
    StatDataset(
        dimension_key="dismissal",
        name="임금체불 + 부당해고 구제신청",
        url="https://labor.moel.go.kr/arrstat/arrstat_list.do",
    ),
    StatDataset(
        dimension_key="dismissal",
        name="중앙노동위원회 사건처리현황",
        url="https://www.nlrc.go.kr/nlrc/contents.do?key=1011",
    ),
)

ABSENT_DIMS: tuple[str, ...] = (
    "probation",
    "penalty_predetermined",
    "non_compete",
    "overtime_premium",
)


def build_catalog() -> CatalogOutput:
    return CatalogOutput(
        available=[asdict(d) for d in CATALOG],
        absent_dims=list(ABSENT_DIMS),
        absent_reason={
            "probation": "공식 통계 부재 (수습기간 통계 미발표)",
            "penalty_predetermined": "공식 통계 부재 (위약·손해배상은 분쟁 사례만 존재)",
            "non_compete": "공식 통계 부재 (경업금지 약정 통계 미수집)",
            "overtime_premium": "dataset 접근 제한 (사업체노동력조사 시계열 일부)",
        },
    )


def main() -> int:
    catalog = build_catalog()
    json.dump(catalog, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
