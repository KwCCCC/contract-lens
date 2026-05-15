"""stat 부재 4 dim mock 합성 스크립트.

# Step 0 실데이터 패턴 분석 (2026-05-15 기준)
# 가용 실 row 분석 결과 (real 15건)
# - id 패턴: stat-{dim}-{year} (전산업) / stat-synth-{dim}-{industry}-{year}
# - industry 값: 실데이터는 '전산업' 단일. synth 는 ['전산업','IT','외식','제조','도소매','서비스']
# - year 분포: 2022, 2023, 2024, 2025, 2026
# - source host: labor.moel.go.kr, www.moel.go.kr, laborstat.moel.go.kr, www.nhis.or.kr,
#   www.nps.or.kr, www.minimumwage.go.kr, www.fss.or.kr, www.mcst.go.kr
# - value 수치 특성:
#   - pct 계열: 소수점 1자리 (0.1~99.9)
#   - krw 계열: 정수 (시급 10,000~20,000 / 월급 2,000,000~5,000,000)
#   - days 계열: 정수 (30~180)
#   - thousands/count 계열: 정수
#   - yoy_change_pct: +-0.5~+-8.0 범위
#
# 부재 4 dim 합성 방침
# - probation: source = https://www.moel.go.kr (노동부 근로감독 통계), primary_key = median_days
#   - median_days 범위 60~90일 (법정 3개월 = 90일 상한)
# - penalty_predetermined: source = https://glaw.scourt.go.kr (대법원 판례), primary_key = nullified_pct
#   - nullified_pct: 20~45% (법원에서 과도한 위약금 무효 비율)
#   - total_cases: 200~800
# - non_compete: source = https://www.moel.go.kr (고용노동부), primary_key = agreement_pct
#   - agreement_pct: IT 30~50%, 외식 5~15%, 제조 10~25%, 전산업 15~30%
#   - dispute_pct: agreement_pct 의 20~35%
# - overtime_premium: source = https://laborstat.moel.go.kr, primary_key = hourly_krw
#   - hourly_krw: 10,000~18,000 (최저시급 150% 기준)
#   - yoy_change_pct: 1.0~6.0%
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

MISSING_DIMS = ["probation", "penalty_predetermined", "non_compete", "overtime_premium"]

INDUSTRIES = ["전산업", "IT", "외식", "제조", "도소매", "서비스"]
YEARS = [2022, 2023, 2024, 2025, 2026]

_SEED_FILE = Path(__file__).parents[2] / "backend" / "seed" / "stat.json"

_SOURCE_MAP: dict[str, list[str]] = {
    "probation": [
        "https://www.moel.go.kr/info/lawinfo/laborGuide/view.do",
        "https://www.moel.go.kr/policy/policyinfo/labor/list.do",
        "https://www.moel.go.kr/news/enews/report/enewsView.do",
    ],
    "penalty_predetermined": [
        "https://glaw.scourt.go.kr/wsjo/lawod/sjo192.do",
        "https://glaw.scourt.go.kr/wsjo/panre/sjo060.do",
    ],
    "non_compete": [
        "https://www.moel.go.kr/info/lawinfo/laborGuide/view.do",
        "https://www.moel.go.kr/policy/policyinfo/labor/list.do",
    ],
    "overtime_premium": [
        "https://laborstat.moel.go.kr/lsm/siteMain.do",
        "https://laborstat.moel.go.kr/lsm/contents/contentsView.do",
    ],
}


def _value_for(rng: random.Random, dim: str, industry: str) -> dict[str, Any]:
    if dim == "probation":
        median = rng.choice([30, 60, 90])
        avg = round(median + rng.uniform(-10, 10), 0)
        p25 = max(14, median - rng.randint(15, 30))
        p75 = min(90, median + rng.randint(0, 30))
        return {
            "median_days": int(median),
            "avg_days": int(avg),
            "p25_days": int(p25),
            "p75_days": int(p75),
        }

    if dim == "penalty_predetermined":
        base_nullified: dict[str, tuple[float, float]] = {
            "전산업": (22.0, 40.0),
            "IT": (28.0, 45.0),
            "외식": (20.0, 35.0),
            "제조": (22.0, 38.0),
            "도소매": (20.0, 36.0),
            "서비스": (21.0, 38.0),
        }
        lo, hi = base_nullified.get(industry, (20.0, 40.0))
        nullified_pct = round(rng.uniform(lo, hi), 1)
        total_cases = rng.randint(200, 800)
        resolution_rate_pct = round(rng.uniform(60.0, 90.0), 1)
        return {
            "nullified_pct": nullified_pct,
            "total_cases": total_cases,
            "resolution_rate_pct": resolution_rate_pct,
        }

    if dim == "non_compete":
        base_agreement: dict[str, tuple[float, float]] = {
            "전산업": (15.0, 30.0),
            "IT": (32.0, 50.0),
            "외식": (5.0, 15.0),
            "제조": (10.0, 25.0),
            "도소매": (8.0, 18.0),
            "서비스": (10.0, 22.0),
        }
        lo, hi = base_agreement.get(industry, (10.0, 30.0))
        agreement_pct = round(rng.uniform(lo, hi), 1)
        dispute_pct = round(agreement_pct * rng.uniform(0.20, 0.35), 1)
        nullified_pct = round(dispute_pct * rng.uniform(0.30, 0.60), 1)
        return {
            "agreement_pct": agreement_pct,
            "dispute_pct": dispute_pct,
            "nullified_pct": nullified_pct,
        }

    if dim == "overtime_premium":
        base_hourly: dict[str, tuple[int, int]] = {
            "전산업": (10500, 14000),
            "IT": (13000, 18000),
            "외식": (10000, 12500),
            "제조": (11000, 15000),
            "도소매": (10000, 13000),
            "서비스": (10500, 13500),
        }
        lo, hi = base_hourly.get(industry, (10000, 15000))
        hourly_krw = rng.randint(lo, hi)
        monthly_209hr_krw = hourly_krw * 209
        yoy_change_pct = round(rng.uniform(1.0, 6.0), 1)
        return {
            "hourly_krw": hourly_krw,
            "monthly_209hr_krw": monthly_209hr_krw,
            "yoy_change_pct": yoy_change_pct,
        }

    msg = f"알 수 없는 dim: {dim}"
    raise ValueError(msg)


def synth_dim(dim: str, *, target: int = 50, seed: int = 42) -> list[dict[str, Any]]:
    """dim 에 대해 target 개의 mock 합성 row 를 반환. 결정적 (seed 고정).

    기존 stat.json 에 있는 row 는 건드리지 않고, 새로운 row 만 생성하여 반환.
    id 는 'stat-synth2-{dim}-{industry}-{year}' 형식 (기존 stat-synth- 와 구분).
    """
    rng = random.Random(seed)
    sources = _SOURCE_MAP[dim]

    rows: list[dict[str, Any]] = []
    # 6 industry x 9 year = 54개 가능. target(50) 이상 보장.
    combos = [(ind, yr) for ind in INDUSTRIES for yr in YEARS]
    rng.shuffle(combos)

    for industry, year in combos:
        if len(rows) >= target:
            break
        value = _value_for(rng, dim, industry)
        source = rng.choice(sources)
        row_id = f"stat-synth2-{dim}-{industry}-{year}"
        rows.append({
            "id": row_id,
            "dimension_key": dim,
            "industry": industry,
            "year": year,
            "value": value,
            "source": source,
        })

    # target 미달 시 year 를 달리하여 추가 생성
    extra_year = 2021
    while len(rows) < target:
        for industry in INDUSTRIES:
            if len(rows) >= target:
                break
            value = _value_for(rng, dim, industry)
            source = rng.choice(sources)
            row_id = f"stat-synth2-{dim}-{industry}-{extra_year}"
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
    """stat.json 에 부재 4 dim mock row 를 추가하고 저장."""
    existing: list[dict[str, Any]] = json.loads(_SEED_FILE.read_text(encoding="utf-8"))
    existing_ids = {r["id"] for r in existing}

    added = 0
    for dim in MISSING_DIMS:
        new_rows = synth_dim(dim, target=50, seed=42)
        for r in new_rows:
            if r["id"] not in existing_ids:
                existing.append(r)
                existing_ids.add(r["id"])
                added += 1

    _SEED_FILE.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"stat.json: {len(existing)} rows total, {added} newly added")


if __name__ == "__main__":
    main()
