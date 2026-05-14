"""표준근로계약서 양식 카탈로그.

고용노동부 표준양식 페이지의 영구 URL 만 dump.
실제 양식 본문 발췌는 Claude sub-agent 가 WebFetch 로 수행 (PROMPTS.md 참조).

사용:
    python -m scripts.seed_collect.fetch_standards > backend/seed/_raw/standard_catalog.json
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from typing import TypedDict


@dataclass
class StandardForm:
    contract_type: str
    name: str
    url: str
    format_note: str


class CatalogOutput(TypedDict):
    forms: list[dict[str, str]]


CATALOG: tuple[StandardForm, ...] = (
    StandardForm(
        contract_type="labor_foreign_worker",
        name="외국인근로자 표준근로계약서",
        url="https://www.moel.go.kr/policy/policydata/view.do?bbs_seq=20211200649",
        format_note="HWP 첨부 — WebFetch HTML 페이지의 본문 + 첨부 파일명 확인",
    ),
    StandardForm(
        contract_type="labor_construction_daily",
        name="건설일용근로자 표준근로계약서",
        url="https://www.moel.go.kr/info/lawinfo/instruction/view.do?bbs_seq=20180100013",
        format_note="HWP/PDF 첨부 — 본문 + 첨부 처리",
    ),
    StandardForm(
        contract_type="labor_minor",
        name="연소근로자 표준근로계약서",
        url="https://www.moel.go.kr/info/lawinfo/instruction/view.do?bbs_seq=20180100013",
        format_note="동일 페이지 내 별지",
    ),
    StandardForm(
        contract_type="labor_simple_labor",
        name="단순노무 표준근로계약서",
        url="https://www.moel.go.kr/info/lawinfo/instruction/view.do?bbs_seq=20180100013",
        format_note="동일 페이지 내 별지",
    ),
)


def build_catalog() -> CatalogOutput:
    return CatalogOutput(forms=[asdict(f) for f in CATALOG])


def main() -> int:
    catalog = build_catalog()
    json.dump(catalog, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
