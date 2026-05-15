"""시드 자료 자동 검수 게이트.

Pydantic schema (backend/src/app/domain/seed_schemas.py) 가 처리하는 검사:
- 필수 필드 NOT NULL
- source URL host suffix
- dimension_key 화이트리스트

본 모듈이 추가로 처리하는 검사:
- id 형식 정규식
- id 중복
- dedupe 튜플
- dim별 floor
- URL liveness (별도 함수, 네트워크 필요)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from app.domain.dim_stat_guide import get_guide
from app.domain.seed_schemas import CaseSeed, StandardSeed, StatSeed
from pydantic import BaseModel, ValidationError
from scripts.check_url_liveness import check_urls

Kind = Literal["precedents", "stat", "standard"]

ID_PATTERNS: dict[Kind, re.Pattern[str]] = {
    "precedents": re.compile(r"^case_[A-Za-z0-9_]+$"),
    "stat": re.compile(r"^stat-[A-Za-z0-9_À-￿-]+-\d{4}$"),
    "standard": re.compile(r"^std-[a-z_]+-[a-z_0-9-]+-\d{3}$"),
}

ALL_DIMS: tuple[str, ...] = (
    "wage_weekly_rest", "annual_leave", "probation",
    "penalty_predetermined", "dismissal", "contract_period",
    "non_compete", "overtime_premium", "social_insurance",
    "severance_pay",
)

STAT_ABSENT_DIMS: frozenset[str] = frozenset({
    "probation", "penalty_predetermined", "non_compete", "overtime_premium",
})


@dataclass
class VerifyResult:
    ok: bool
    rejected: list[dict[str, Any]] = field(default_factory=list)
    failures: list[dict[str, Any]] = field(default_factory=list)


def verify_id_formats(rows: list[dict[str, Any]], *, kind: Kind) -> VerifyResult:
    pattern = ID_PATTERNS[kind]
    rejected: list[dict[str, Any]] = []
    for r in rows:
        if not pattern.match(r["id"]):
            rejected.append({
                "row": r,
                "reason": f"id format mismatch (expected {pattern.pattern})",
            })
    return VerifyResult(ok=not rejected, rejected=rejected)


def verify_dedupe(rows: list[dict[str, Any]], *, kind: Kind) -> VerifyResult:
    seen: dict[tuple[Any, ...], dict[str, Any]] = {}
    rejected: list[dict[str, Any]] = []
    for r in rows:
        if kind == "precedents":
            key: tuple[Any, ...] = ("case_no", r.get("case_no"))
        elif kind == "stat":
            key = (
                r.get("dimension_key"),
                r.get("industry"),
                r.get("year"),
                r.get("source"),
            )
        else:
            key = (r.get("contract_type"), r.get("base_id"))
        if key in seen:
            rejected.append({"row": r, "reason": f"dedupe collision: {key}"})
        else:
            seen[key] = r
    return VerifyResult(ok=not rejected, rejected=rejected)


def verify_dim_floor(rows: list[dict[str, Any]], *, kind: Kind) -> VerifyResult:
    counts: Counter[str] = Counter()
    for r in rows:
        if kind == "standard":
            for d in r.get("dimension_keys", []):
                counts[d] += 1
        else:
            counts[r["dimension_key"]] += 1

    failures: list[dict[str, Any]] = []
    for dim in ALL_DIMS:
        if kind == "precedents":
            if counts[dim] < 1:
                failures.append({"dim": dim, "have": counts[dim], "need": 1, "kind": kind})
        elif kind == "stat":
            if dim in STAT_ABSENT_DIMS:
                continue
            if counts[dim] < 3:
                failures.append({"dim": dim, "have": counts[dim], "need": 3, "kind": kind})

    return VerifyResult(ok=not failures, failures=failures)


def verify_id_unique(rows: list[dict[str, Any]]) -> VerifyResult:
    counts = Counter(r["id"] for r in rows)
    rejected = [
        {"row": r, "reason": f"duplicate id: {r['id']}"}
        for r in rows if counts[r["id"]] > 1
    ]
    return VerifyResult(ok=not rejected, rejected=rejected)


def verify_url_liveness(rows: list[dict[str, Any]]) -> VerifyResult:
    """모든 row 의 source URL HTTP HEAD/GET 검사.

    backend/scripts/check_url_liveness.py 의 check_urls 재사용.
    네트워크 필요. CI 에서 skip 대상.
    """
    urls = list({r["source"] for r in rows})
    results = check_urls(urls)
    dead = {r["url"] for r in results if not r["ok"]}
    rejected = [
        {"row": r, "reason": f"source URL dead: {r['source']}"}
        for r in rows if r["source"] in dead
    ]
    return VerifyResult(ok=not rejected, rejected=rejected)


def verify_pydantic(rows: list[dict[str, Any]], *, kind: Kind) -> VerifyResult:
    """Pydantic schema 검증 (필수 필드, URL suffix, dim 키)."""
    _model_map: dict[Kind, type[BaseModel]] = {
        "precedents": CaseSeed,
        "stat": StatSeed,
        "standard": StandardSeed,
    }
    model = _model_map[kind]
    rejected: list[dict[str, Any]] = []
    for r in rows:
        try:
            model.model_validate(r)
        except ValidationError as exc:
            rejected.append({"row": r, "reason": f"schema fail: {exc}"})
    return VerifyResult(ok=not rejected, rejected=rejected)


def check_stat_primary_key(rows: list[dict]) -> list[str]:
    """Rule 9: stat row 는 DIM_STAT_GUIDE[dim].primary_key 를 value 에 포함해야 함."""
    errors: list[str] = []
    for r in rows:
        dim = r.get("dimension_key")
        guide = get_guide(dim) if dim else None
        if guide is None:
            continue  # unknown dim 은 다른 룰에서 처리
        pk = guide["primary_key"]
        value = r.get("value", {})
        if pk not in value:
            errors.append(
                f"id={r.get('id')} dim={dim} 의 primary_key={pk} 가 value 에 없음"
            )
    return errors


def run_all(
    rows: list[dict[str, Any]],
    *,
    kind: Kind,
    check_liveness: bool = False,
) -> dict[str, VerifyResult]:
    return {
        "pydantic": verify_pydantic(rows, kind=kind),
        "id_format": verify_id_formats(rows, kind=kind),
        "id_unique": verify_id_unique(rows),
        "dedupe": verify_dedupe(rows, kind=kind),
        "dim_floor": verify_dim_floor(rows, kind=kind),
        **({"liveness": verify_url_liveness(rows)} if check_liveness else {}),
    }


def main() -> int:
    parser = argparse.ArgumentParser(prog="verify_seed")
    parser.add_argument("file", type=Path, help="자료 JSON 경로")
    parser.add_argument("--kind", choices=["precedents", "stat", "standard"], required=True)
    parser.add_argument("--liveness", action="store_true", help="URL liveness 검사 (네트워크 필요)")
    args = parser.parse_args()

    rows = json.loads(args.file.read_text(encoding="utf-8"))
    results = run_all(rows, kind=args.kind, check_liveness=args.liveness)

    failed: list[str] = []
    for name, res in results.items():
        if not res.ok:
            failed.append(name)
            print(f"[FAIL] {name}: {len(res.rejected) + len(res.failures)} issue(s)", file=sys.stderr)
            for item in (res.rejected[:5] + res.failures[:5]):
                print(f"  - {item}", file=sys.stderr)

    if args.kind == "stat":
        err9 = check_stat_primary_key(rows)
        if err9:
            print(f"Rule 9 (stat primary_key) 위반 {len(err9)}건:", file=sys.stderr)
            for e in err9:
                print(f"  - {e}", file=sys.stderr)
            failed.append("stat_primary_key")

    if failed:
        print(f"\nFAILED checks: {failed}", file=sys.stderr)
        return 1
    print(f"all checks PASS ({args.kind}, {len(rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
