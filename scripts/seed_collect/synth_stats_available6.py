"""stat 가용 6 dim primary_key 보강 + mock 합성 스크립트.

# Step 0 실데이터 패턴 분석 (2026-05-15 기준)
#
# === wage_weekly_rest: 12 real ===
# - primary_key: hourly_krw (실데이터 범위: 9860~10320 원)
# - alt 키: hourly_minimum_krw, min_wage_hourly_krw, hourly_wage_krw
# - source host: www.minimumwage.go.kr, laborstat.moel.go.kr, www.moel.go.kr, www.index.go.kr
# - years: 2020~2026
# - 기타 키: monthly_209hr_krw(정수), increase_pct(소수1자리), avg_monthly_total_wage_1000krw(정수)
#
# === annual_leave: 4 real ===
# - primary_key: avg_used_days (실데이터 값: 13.1일)
# - alt 키: 없음 (work_hours 계열은 동등 의미 아님)
# - source host: www.mcst.go.kr, www.index.go.kr, laborstat.moel.go.kr
# - years: 2022~2024
# - 기타 키: avg_special_leave_days, size_5_9_days~size_100plus_days, autonomy_pct, avg_monthly_work_hours
#
# === contract_period: 5 real ===
# - primary_key: fixed_term_ratio_pct (실데이터 값: 11.8%)
# - alt 키: nonregular_ratio_pct (동등 의미로 판단)
# - source host: laborstat.moel.go.kr, www.moel.go.kr, www.kostat.go.kr
# - years: 2022~2025
# - 기타 키: nonregular_workers_thousands, yoy_change_thousands, avg_tenure_months
#
# === social_insurance: 9 real ===
# - primary_key: workplace_general_thousands (실데이터 값: 31975천명, 건강보험 직장가입자)
# - alt 키: 없음 (workplace_subscribers 는 국민연금 개념, 단위 다름)
# - source host: www.nhis.or.kr, www.nps.or.kr, www.moel.go.kr, www.index.go.kr
# - years: 2019~2026
# - 기타 키: regional_thousands, total_thousands, workplace_subscribers (pension)
#
# === severance_pay: 4 real ===
# - primary_key: total_assets_trillion_krw (실데이터 범위: 147.0~431.7 조원)
# - alt 키: 없음 (arrears 는 동등 의미 아님 — 퇴직연금 vs 임금체불)
# - source host: www.fss.or.kr, labor.moel.go.kr, www.index.go.kr
# - years: 2024~2025
# - 기타 키: adopting_workplaces_thousands, dc_type_share_pct, yoy_change_pct
#
# === dismissal: 4 real ===
# - primary_key: affected_workers (실데이터 값: 262304명)
# - alt 키: 없음 (arrears_100m_krw 는 금액이지 피해 근로자 수 아님)
# - source host: labor.moel.go.kr
# - years: 2024~2025
# - 기타 키: total_arrears_100m_krw, resolution_rate_pct, unresolved_100m_krw, yoy_change_pct
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

AVAILABLE_DIMS = [
    "wage_weekly_rest",
    "annual_leave",
    "contract_period",
    "social_insurance",
    "severance_pay",
    "dismissal",
]

# primary_key 누락 시 동등 의미로 복사 가능한 alt 키 매핑
# 형식: primary_key -> [alt_key1, alt_key2, ...]
EQUIVALENT_KEYS: dict[str, list[str]] = {
    # wage_weekly_rest: hourly_krw
    "hourly_krw": ["hourly_minimum_krw", "min_wage_hourly_krw", "hourly_wage_krw"],
    # annual_leave: avg_used_days
    # avg_days 는 기존 synth1 row 에서 사용된 키 (연차 평균 사용일 동등 의미)
    "avg_used_days": ["avg_days"],
    # contract_period: fixed_term_ratio_pct
    "fixed_term_ratio_pct": ["nonregular_ratio_pct"],
    # social_insurance: workplace_general_thousands — 동등 alt 없음 (단위 다름)
    "workplace_general_thousands": [],
    # severance_pay: total_assets_trillion_krw — 동등 alt 없음
    "total_assets_trillion_krw": [],
    # dismissal: affected_workers — 동등 alt 없음
    "affected_workers": [],
}

_DIM_TO_PK: dict[str, str] = {
    "wage_weekly_rest": "hourly_krw",
    "annual_leave": "avg_used_days",
    "contract_period": "fixed_term_ratio_pct",
    "social_insurance": "workplace_general_thousands",
    "severance_pay": "total_assets_trillion_krw",
    "dismissal": "affected_workers",
    "probation": "median_days",
    "penalty_predetermined": "nullified_pct",
    "non_compete": "agreement_pct",
    "overtime_premium": "hourly_krw",
}

INDUSTRIES = ["전산업", "IT", "외식", "제조", "도소매", "서비스"]
YEARS = [2022, 2023, 2024, 2025, 2026]

_SEED_FILE = Path(__file__).parents[2] / "backend" / "seed" / "stat.json"

_SOURCE_MAP: dict[str, list[str]] = {
    "wage_weekly_rest": [
        "https://www.minimumwage.go.kr/minWage/policy/decisionMain.do",
        "https://laborstat.moel.go.kr/lsm/siteMain.do",
        "https://www.moel.go.kr/info/lawinfo/laborGuide/view.do",
        "https://www.index.go.kr/unify/idx-info.do?idxCd=4217",
    ],
    "annual_leave": [
        "https://www.mcst.go.kr/kor/s_policy/dept/deptView.jsp?pSeq=2061&pDataCD=0417000000",
        "https://www.index.go.kr/unify/idx-info.do?idxCd=4217",
        "https://laborstat.moel.go.kr/lsm/siteMain.do",
    ],
    "contract_period": [
        "https://laborstat.moel.go.kr/lsm/bbs/selectBbsDetail.do?bbsId=LSS106&bbsSn=1296",
        "https://www.moel.go.kr/news/enews/report/enewsView.do",
        "https://www.kostat.go.kr/eboard.es?mid=a10301010000&bid=206",
    ],
    "social_insurance": [
        "https://www.nhis.or.kr/announce/wbhaec11401m01.do",
        "https://www.index.go.kr/unify/idx-info.do?idxCd=4217",
        "https://www.moel.go.kr/policy/policyinfo/labor/list.do",
    ],
    "severance_pay": [
        "https://www.fss.or.kr/fss/lifeplan/statsSvings/list.do?menuNo=201020",
        "https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1769",
        "https://labor.moel.go.kr/arrstat/arrstat_list.do",
    ],
    "dismissal": [
        "https://labor.moel.go.kr/arrstat/arrstat_list.do",
    ],
}


def augment_real_row(row: dict[str, Any]) -> dict[str, Any] | None:
    """real row 에 primary_key 가 없으면 EQUIVALENT_KEYS 에서 복사하여 새 dict 반환.

    primary_key 가 이미 있으면 복사본 그대로 반환.
    동등 키도 없으면 None 반환 (reject).
    in-place 변형 금지 — 항상 새 dict 반환.
    """
    dim = row["dimension_key"]
    pk = _DIM_TO_PK.get(dim)
    if pk is None:
        return None

    value = row["value"]
    if pk in value:
        return {**row, "value": dict(value)}

    alts = EQUIVALENT_KEYS.get(pk, [])
    for alt in alts:
        if alt in value:
            new_value = dict(value)
            new_value[pk] = new_value[alt]
            return {**row, "value": new_value}

    return None


def _value_for(rng: random.Random, dim: str, industry: str) -> dict[str, Any]:
    if dim == "wage_weekly_rest":
        # 실데이터 범위: 9860~10320 원 (±10% = 8874~11352)
        base: dict[str, tuple[int, int]] = {
            "전산업": (9700, 10500),
            "IT": (12000, 16000),
            "외식": (9700, 11000),
            "제조": (10500, 14000),
            "도소매": (9700, 11500),
            "서비스": (10000, 13000),
        }
        lo, hi = base.get(industry, (9700, 11000))
        hourly_krw = rng.randint(lo, hi)
        monthly_209hr_krw = hourly_krw * 209
        increase_pct = round(rng.uniform(1.0, 5.0), 1)
        return {
            "hourly_krw": hourly_krw,
            "monthly_209hr_krw": monthly_209hr_krw,
            "increase_pct": increase_pct,
        }

    if dim == "annual_leave":
        # 실데이터: avg_used_days=13.1, size별 11.2~13.9일
        base_days: dict[str, tuple[float, float]] = {
            "전산업": (11.5, 14.2),
            "IT": (13.0, 16.0),
            "외식": (8.0, 11.5),
            "제조": (11.0, 14.0),
            "도소매": (9.0, 12.5),
            "서비스": (10.0, 13.5),
        }
        lo_d, hi_d = base_days.get(industry, (10.0, 14.0))
        avg_used_days = round(rng.uniform(lo_d, hi_d), 1)
        autonomy_pct = round(rng.uniform(70.0, 90.0), 1)
        return {
            "avg_used_days": avg_used_days,
            "autonomy_pct": autonomy_pct,
        }

    if dim == "contract_period":
        # 실데이터: fixed_term_ratio_pct=11.8% (전산업)
        base_ratio: dict[str, tuple[float, float]] = {
            "전산업": (10.5, 13.0),
            "IT": (8.0, 15.0),
            "외식": (18.0, 30.0),
            "제조": (8.0, 14.0),
            "도소매": (15.0, 25.0),
            "서비스": (14.0, 22.0),
        }
        lo_r, hi_r = base_ratio.get(industry, (10.0, 20.0))
        fixed_term_ratio_pct = round(rng.uniform(lo_r, hi_r), 1)
        written_contract_rate_pct = round(rng.uniform(72.0, 88.0), 1)
        return {
            "fixed_term_ratio_pct": fixed_term_ratio_pct,
            "written_contract_rate_pct": written_contract_rate_pct,
        }

    if dim == "social_insurance":
        # 실데이터: workplace_general_thousands=31975천명 (±10% = 28778~35173)
        base_wp: dict[str, tuple[int, int]] = {
            "전산업": (29000, 35000),
            "IT": (800, 1200),
            "외식": (400, 700),
            "제조": (3000, 5000),
            "도소매": (2000, 3500),
            "서비스": (5000, 8000),
        }
        lo_w, hi_w = base_wp.get(industry, (1000, 5000))
        workplace_general_thousands = rng.randint(lo_w, hi_w)
        regional_thousands = rng.randint(int(workplace_general_thousands * 0.4), int(workplace_general_thousands * 0.6))
        total_thousands = workplace_general_thousands + regional_thousands
        return {
            "workplace_general_thousands": workplace_general_thousands,
            "regional_thousands": regional_thousands,
            "total_thousands": total_thousands,
        }

    if dim == "severance_pay":
        # 실데이터: total_assets_trillion_krw=147.0~431.7 조원 (±10% = 132.3~474.9)
        base_assets: dict[str, tuple[float, float]] = {
            "전산업": (147.0, 474.9),
            "IT": (15.0, 60.0),
            "외식": (2.0, 8.0),
            "제조": (40.0, 120.0),
            "도소매": (10.0, 35.0),
            "서비스": (20.0, 70.0),
        }
        lo_a, hi_a = base_assets.get(industry, (10.0, 200.0))
        total_assets_trillion_krw = round(rng.uniform(lo_a, hi_a), 1)
        yoy_change_pct = round(rng.uniform(5.0, 15.0), 1)
        return {
            "total_assets_trillion_krw": total_assets_trillion_krw,
            "yoy_change_pct": yoy_change_pct,
        }

    if dim == "dismissal":
        # 실데이터: affected_workers=262304명 (±10% = 236074~288534)
        base_workers: dict[str, tuple[int, int]] = {
            "전산업": (236000, 288000),
            "IT": (5000, 15000),
            "외식": (30000, 60000),
            "제조": (50000, 90000),
            "도소매": (25000, 50000),
            "서비스": (40000, 80000),
        }
        lo_w2, hi_w2 = base_workers.get(industry, (10000, 100000))
        affected_workers = rng.randint(lo_w2, hi_w2)
        total_arrears_100m_krw = rng.randint(10000, 25000)
        resolution_rate_pct = round(rng.uniform(85.0, 95.0), 1)
        return {
            "affected_workers": affected_workers,
            "total_arrears_100m_krw": total_arrears_100m_krw,
            "resolution_rate_pct": resolution_rate_pct,
        }

    msg = f"알 수 없는 dim: {dim}"
    raise ValueError(msg)


def synth_dim(
    dim: str,
    *,
    target: int = 50,
    seed: int = 42,
    existing_dedupe_keys: set[tuple[Any, ...]] | None = None,
) -> list[dict[str, Any]]:
    """dim 에 대해 target 개의 mock 합성 row 를 반환. 결정적 (seed 고정).

    id 는 'stat-synth2-{dim}-{industry}-{year}' 형식. 기존 stat-synth- 와 구분.
    existing_dedupe_keys: (dim, industry, year, source) 튜플 집합. 충돌 회피.
    """
    rng = random.Random(seed)
    sources = _SOURCE_MAP[dim]
    seen_keys = set(existing_dedupe_keys) if existing_dedupe_keys else set()

    rows: list[dict[str, Any]] = []
    combos = [(ind, yr) for ind in INDUSTRIES for yr in YEARS]
    rng.shuffle(combos)

    def _pick_source(industry: str, year: int) -> str | None:
        """충돌하지 않는 source 를 순회 탐색. 없으면 None."""
        shuffled = list(sources)
        rng_local = random.Random(seed ^ hash((industry, year)))
        rng_local.shuffle(shuffled)
        for s in shuffled:
            if (dim, industry, year, s) not in seen_keys:
                return s
        return None

    for industry, year in combos:
        if len(rows) >= target:
            break
        source = _pick_source(industry, year)
        if source is None:
            continue
        value = _value_for(rng, dim, industry)
        row_id = f"stat-synth2-{dim}-{industry}-{year}"
        seen_keys.add((dim, industry, year, source))
        rows.append({
            "id": row_id,
            "dimension_key": dim,
            "industry": industry,
            "year": year,
            "value": value,
            "source": source,
        })

    extra_year = 2021
    while len(rows) < target:
        for industry in INDUSTRIES:
            if len(rows) >= target:
                break
            source = _pick_source(industry, extra_year)
            if source is None:
                continue
            value = _value_for(rng, dim, industry)
            row_id = f"stat-synth2-{dim}-{industry}-{extra_year}"
            seen_keys.add((dim, industry, extra_year, source))
            rows.append({
                "id": row_id,
                "dimension_key": dim,
                "industry": industry,
                "year": extra_year,
                "value": value,
                "source": source,
            })
        extra_year -= 1

    return rows


def main() -> None:
    """stat.json 에서 (1) primary_key 보강, (2) 가용 6 dim mock 추가, (3) 저장.

    모든 dim 의 기존 row (실데이터 + synth1) 를 augment 처리.
    primary_key 가 없고 동등 키도 없는 row 는 reject.
    가용 6 dim 은 synth2 로 50 row 보장.
    """
    existing: list[dict[str, Any]] = json.loads(_SEED_FILE.read_text(encoding="utf-8"))
    existing_ids = {r["id"] for r in existing}

    augmented_rows: list[dict[str, Any]] = []
    rejected: list[str] = []

    for r in existing:
        # synth2 (이번 스크립트 이전 실행 산출물) 는 그대로
        if "synth2" in r["id"]:
            augmented_rows.append(r)
            continue

        result = augment_real_row(r)
        if result is None:
            rejected.append(r["id"])
            print(f"  REJECT: {r['id']} (primary_key 및 동등 키 없음)")
        else:
            augmented_rows.append(result)

    # 기존 dedupe 키 수집 (dim, industry, year, source) — 신규 mock 충돌 방지
    existing_dedupe_keys: set[tuple[Any, ...]] = {
        (r.get("dimension_key"), r.get("industry"), r.get("year"), r.get("source"))
        for r in augmented_rows
    }
    working_ids = {r["id"] for r in augmented_rows}

    added = 0
    for dim in AVAILABLE_DIMS:
        new_rows = synth_dim(dim, target=50, seed=42, existing_dedupe_keys=existing_dedupe_keys)
        for r in new_rows:
            if r["id"] not in working_ids and r["id"] not in existing_ids:
                augmented_rows.append(r)
                working_ids.add(r["id"])
                existing_dedupe_keys.add(
                    (r["dimension_key"], r["industry"], r["year"], r["source"])
                )
                added += 1

    _SEED_FILE.write_text(
        json.dumps(augmented_rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"stat.json: {len(augmented_rows)} rows total, {added} mock 추가, {len(rejected)} rejected")
    if rejected:
        print(f"rejected ids: {rejected}")


if __name__ == "__main__":
    main()
