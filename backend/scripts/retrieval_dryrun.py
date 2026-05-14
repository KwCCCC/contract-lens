from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.domain.seed_loader import load_cases, load_standards, load_stats
from app.services.retrieval.bm25_index import _tokenize, build_bm25_indexes

_DIM_SAMPLE_CLAUSES: dict[str, str] = {
    "wage_weekly_rest": "사용자는 근로자에게 매월 정해진 임금을 통화로 직접 지급하며 매주 1일의 유급주휴일을 부여한다. wage_weekly_rest",
    "annual_leave": "근로자는 1년간 80% 이상 출근 시 15일의 연차유급휴가를 사용할 수 있다. annual_leave",
    "probation": "최초 입사 후 3개월간을 수습기간으로 하며 수습기간 중 임금은 정규 임금의 90%로 한다. probation",
    "penalty_predetermined": "근로자가 본 계약을 위반하여 회사에 손해를 끼친 경우 3개월분 임금에 해당하는 위약금을 지급한다. penalty_predetermined",
    "dismissal": "회사는 근로자를 해고하고자 할 때 30일 전에 예고하여야 하며 그러하지 아니한 경우 30일분 통상임금을 지급한다. dismissal",
    "contract_period": "본 계약의 계약기간은 2026년 1월 1일부터 2026년 12월 31일까지로 하며 갱신 시 1개월 전 서면 통보한다. contract_period",
    "non_compete": "근로자는 퇴사 후 2년간 회사와 경쟁관계에 있는 동종 업종 회사에 취업하거나 사업을 영위할 수 없다. non_compete",
    "overtime_premium": "연장근로·야간근로·휴일근로에 대해서는 통상임금의 100분의 50을 가산하여 지급한다. overtime_premium",
    "social_insurance": "사용자는 근로자에 대해 국민연금·건강보험·고용보험·산재보험 등 4대 사회보험에 가입한다. social_insurance",
    "severance_pay": "근로자가 1년 이상 계속 근무한 경우 사용자는 30일분 이상의 평균임금을 퇴직금으로 지급한다. severance_pay",
}


def _has_dim_hit_in_topk(
    *,
    query: str,
    bm25: Any,
    row_dims: list[list[str] | str],
    target_dim: str,
    k: int = 20,
) -> bool:
    """BM25 top-K 후보 중 row_dims[idx] 가 target_dim 을 포함하면 hit.

    row_dims[i] 는 standards 의 경우 list[str] (다중 매핑), precedents/stats 는 str.
    """
    tokens = _tokenize(query)
    scores = bm25.get_scores(tokens)
    indexed = sorted(enumerate(scores), key=lambda kv: kv[1], reverse=True)[:k]
    for idx, _ in indexed:
        dims = row_dims[idx]
        if isinstance(dims, list):
            if target_dim in dims:
                return True
        else:
            if dims == target_dim:
                return True
    return False


def run_dryrun() -> dict[str, Any]:
    indexes = build_bm25_indexes()

    seeds_dir = Path(get_settings().seeds_dir)
    standards = load_standards(seeds_dir / "standard.json")
    precedents = load_cases(seeds_dir / "precedents.json")
    stats = load_stats(seeds_dir / "stat.json")

    std_dims: list[list[str] | str] = [list(s.dimension_keys) for s in standards]
    prec_dims: list[list[str] | str] = [p.dimension_key for p in precedents]
    stat_dims: list[list[str] | str] = [s.dimension_key for s in stats]

    if indexes.standards is None or indexes.precedents is None or indexes.stats is None:
        raise RuntimeError("BM25 인덱스 구축 실패 — 시드 비어있음")

    results: list[dict[str, Any]] = []
    for dim, clause in _DIM_SAMPLE_CLAUSES.items():
        results.append({
            "dim": dim,
            "standard_hit": _has_dim_hit_in_topk(
                query=clause,
                bm25=indexes.standards,
                row_dims=std_dims,
                target_dim=dim,
            ),
            "precedent_hit": _has_dim_hit_in_topk(
                query=clause,
                bm25=indexes.precedents,
                row_dims=prec_dims,
                target_dim=dim,
            ),
            "stat_hit": _has_dim_hit_in_topk(
                query=clause,
                bm25=indexes.stats,
                row_dims=stat_dims,
                target_dim=dim,
            ),
        })

    total = len(results)
    standard_hit_rate = sum(1 for r in results if r["standard_hit"]) / total
    precedent_hit_rate = sum(1 for r in results if r["precedent_hit"]) / total
    stat_hit_rate = sum(1 for r in results if r["stat_hit"]) / total

    return {
        "per_dim": results,
        "standard_hit_rate": standard_hit_rate,
        "precedent_hit_rate": precedent_hit_rate,
        "stat_hit_rate": stat_hit_rate,
        "min_hit_rate": min(standard_hit_rate, precedent_hit_rate, stat_hit_rate),
    }


def main() -> int:
    result = run_dryrun()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["min_hit_rate"] >= 0.9 else 1


if __name__ == "__main__":
    sys.exit(main())
