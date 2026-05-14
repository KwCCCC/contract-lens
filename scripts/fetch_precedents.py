"""법제처 LawSearch OpenAPI 로 dimension 별 판례 후보 메타 수집.

사용:
    export LAWSEARCH_API_KEY=<your_key>
    python scripts/fetch_precedents.py

옵션:
    --per-keyword N       키워드당 keep 목표 수 (기본 3, 필터 통과 row 기준)
    --sleep S             호출 간 sleep 초 (기본 1.0)
    --output PATH         출력 경로 (기본 backend/seed/_raw/precedents_raw.json)
    --dimensions D1 D2... 특정 dimension 만 처리

산출은 raw 후보 dump. 사람 검수 게이트 (spec-15 §3.5) 통과 후
backend/seed/precedents.json 으로 정제·이관.

필터:
- 참조조문에 노동 관련 법령 포함 필수
- 판결요지 비어있는 row 제외
- 전역 case_number dedupe (한 사건은 1번만)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

LIST_URL = "http://www.law.go.kr/DRF/lawSearch.do"
DETAIL_URL = "http://www.law.go.kr/DRF/lawService.do"

DIMENSION_KEYWORDS: dict[str, list[str]] = {
    "penalty_predetermined": [
        "근로기준법 제20조",
        "위약 예정",
        "손해배상 예정 무효",
    ],
    "dismissal": [
        "근로기준법 제26조 해고예고",
        "부당해고 구제",
        "통상해고 정당사유",
        "해고예고수당 미지급",
    ],
    "non_compete": [
        "근로자 경업금지",
        "퇴직 후 경업금지",
        "전직금지 약정 효력",
    ],
    "probation": [
        "수습근로자 최저임금",
        "수습기간 임금 감액",
        "수습평가 해고",
    ],
    "annual_leave": [
        "근로기준법 제60조 연차",
        "연차휴가 미사용 수당",
        "연차 사용촉진",
    ],
    "wage_weekly_rest": [
        "최저임금법 위반",
        "근로기준법 제55조 주휴",
        "통상임금 산정",
    ],
    "contract_period": [
        "기간제 및 단시간근로자 갱신",
        "갱신기대권",
        "기간제 무기계약 전환",
    ],
    "overtime_premium": [
        "근로기준법 제56조 가산임금",
        "연장근로 가산수당",
        "포괄임금제 가산수당",
    ],
    "social_insurance": [
        "근로자 4대보험 가입",
        "고용보험 사업주 신고",
        "산재보험 적용 제외",
    ],
    "severance_pay": [
        "근로자퇴직급여 보장법 미지급",
        "퇴직금 산정 평균임금",
        "퇴직연금 미가입",
    ],
}

LABOR_LAW_TERMS: tuple[str, ...] = (
    "근로기준법",
    "근로자퇴직급여",
    "최저임금법",
    "고용보험법",
    "산업안전보건법",
    "기간제 및 단시간근로자",
    "남녀고용평등",
    "노동조합",
    "근로자참여",
)

SERIAL_KEYS = ("판례정보일련번호", "판례일련번호", "ID", "id")


def fetch_json(url: str, params: dict[str, str], timeout: float = 30.0) -> Any:
    qs = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    full = f"{url}?{qs}"
    with urllib.request.urlopen(full, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body)


def _extract_items(data: Any) -> list[dict[str, Any]]:
    if not isinstance(data, dict):
        return []
    for container_key in ("PrecSearch", "prec", "Prec"):
        container = data.get(container_key)
        if isinstance(container, list):
            return container
        if isinstance(container, dict):
            for inner_key in ("prec", "Prec"):
                items = container.get(inner_key)
                if isinstance(items, list):
                    return items
                if isinstance(items, dict):
                    return [items]
    return []


def search_list(api_key: str, keyword: str, display: int) -> list[dict[str, Any]]:
    try:
        data = fetch_json(LIST_URL, {
            "OC": api_key,
            "target": "prec",
            "type": "JSON",
            "query": keyword,
            "search": "2",
            "display": str(display),
            "page": "1",
            "sort": "ddes",
        })
    except Exception as e:
        print(f"  WARN list call failed: {keyword} — {e}", file=sys.stderr)
        return []
    return _extract_items(data)


def get_serial(item: dict[str, Any]) -> str | None:
    for key in SERIAL_KEYS:
        v = item.get(key)
        if v:
            return str(v)
    return None


def fetch_detail(api_key: str, serial: str) -> dict[str, Any] | None:
    try:
        data = fetch_json(DETAIL_URL, {
            "OC": api_key,
            "target": "prec",
            "type": "JSON",
            "ID": serial,
        })
    except Exception as e:
        print(f"  WARN detail call failed: {serial} — {e}", file=sys.stderr)
        return None
    if not isinstance(data, dict):
        return None
    for container_key in ("PrecService", "prec", "Prec"):
        inner = data.get(container_key)
        if isinstance(inner, dict):
            return inner
    return data


def passes_filter(detail: dict[str, Any] | None) -> tuple[bool, str]:
    if not detail:
        return False, "no_detail"
    holding = detail.get("판결요지") or ""
    if not holding.strip():
        return False, "empty_holding"
    refs = detail.get("참조조문") or ""
    if not any(term in refs for term in LABOR_LAW_TERMS):
        return False, "no_labor_law_ref"
    return True, "ok"


def main(argv: list[str] | None = None) -> int:  # noqa: PLR0912
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-keyword", type=int, default=5)
    parser.add_argument("--sleep", type=float, default=1.0)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("backend/seed/_raw/precedents_raw.json"),
    )
    parser.add_argument("--dimensions", nargs="*", default=None)
    args = parser.parse_args(argv)

    api_key = os.environ.get("LAWSEARCH_API_KEY")
    if not api_key:
        print("ERROR LAWSEARCH_API_KEY 환경변수 미설정", file=sys.stderr)
        return 1

    targets = DIMENSION_KEYWORDS
    if args.dimensions:
        unknown = set(args.dimensions) - set(DIMENSION_KEYWORDS)
        if unknown:
            print(f"ERROR unknown dimensions: {sorted(unknown)}", file=sys.stderr)
            return 1
        targets = {k: v for k, v in DIMENSION_KEYWORDS.items() if k in args.dimensions}

    collected: list[dict[str, Any]] = []
    seen_case_numbers: set[str] = set()
    skip_counts: Counter[str] = Counter()
    display = min(max(args.per_keyword * 5, 20), 100)

    for dim, keywords in targets.items():
        print(f"[{dim}] keywords={keywords}", file=sys.stderr)
        for kw in keywords:
            time.sleep(args.sleep)
            items = search_list(api_key, kw, display=display)
            kept = 0
            for it in items:
                if kept >= args.per_keyword:
                    break
                case_no = (it.get("사건번호") or "").strip()
                if case_no and case_no in seen_case_numbers:
                    skip_counts["dup_case_no"] += 1
                    continue
                serial = get_serial(it)
                if not serial:
                    skip_counts["no_serial"] += 1
                    continue
                time.sleep(args.sleep)
                detail = fetch_detail(api_key, serial)
                ok, reason = passes_filter(detail)
                if not ok:
                    skip_counts[reason] += 1
                    continue
                collected.append({
                    "dimension_key": dim,
                    "search_keyword": kw,
                    "list_meta": it,
                    "detail": detail,
                })
                if case_no:
                    seen_case_numbers.add(case_no)
                kept += 1
            print(
                f"  '{kw}' list_hit={len(items)} kept={kept}",
                file=sys.stderr,
            )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(collected, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        f"\nDONE collected={len(collected)} → {args.output}",
        file=sys.stderr,
    )
    if skip_counts:
        print("skip counts:", file=sys.stderr)
        for reason, n in skip_counts.most_common():
            print(f"  {reason}: {n}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
