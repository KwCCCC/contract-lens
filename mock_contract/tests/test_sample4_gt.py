"""sample-4-complex.gt.json 스키마 / 일관성 검증."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

MOCK_DIR = Path(__file__).resolve().parents[1]
GT_PATH = MOCK_DIR / "sample-4-complex.gt.json"
HTML_PATH = MOCK_DIR / "sample-4-complex.html"


def _gt() -> dict[str, Any]:
    return json.loads(GT_PATH.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def test_gt_exists() -> None:
    assert GT_PATH.exists()


def test_gt_required_top_fields() -> None:
    gt = _gt()
    for key in ("sample_id", "difficulty", "scenario", "pages", "fields", "handwritten_clauses", "stamps", "signatures", "tables"):
        assert key in gt, f"missing top key: {key}"
    assert gt["sample_id"] == "sample-4-complex"
    assert gt["difficulty"] == "L3"
    assert gt["pages"] == 2


def test_gt_fields_match_html() -> None:
    gt = _gt()
    html = HTML_PATH.read_text(encoding="utf-8")
    f = gt["fields"]
    assert f["company_name"] in html
    assert f["ceo_name"] in html
    assert f["employee_name"] in html
    assert f"{f['monthly_wage']:,}" in html


def test_gt_stamp_and_signature_counts() -> None:
    gt = _gt()
    assert len(gt["stamps"]) == 3
    assert sum(1 for s in gt["stamps"] if s["overlaps_table"]) == 2
    assert len(gt["signatures"]) == 2


def test_gt_handwritten_clauses_in_html() -> None:
    gt = _gt()
    html = HTML_PATH.read_text(encoding="utf-8")
    assert len(gt["handwritten_clauses"]) == 3
    for clause in gt["handwritten_clauses"]:
        assert clause in html, f"handwritten clause missing in HTML: {clause}"


def test_gt_payroll_table_sum_consistency() -> None:
    gt = _gt()
    payroll = gt["tables"][0]["rows"]
    items = {r["항목"]: r["금액"] for r in payroll}
    expected_total = items["기본급"] + items["식대"] + items["교통비"] + items["국민연금"] + items["건강보험"] + items["소득세"]
    assert items["실수령"] == expected_total, f"payroll sum mismatch: expected {expected_total}, got {items['실수령']}"
