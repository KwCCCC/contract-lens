from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.seed_collect.verify_seed import (
    verify_id_formats,
    verify_dedupe,
    verify_dim_floor,
    VerifyResult,
)


def test_verify_id_format_precedents_pass() -> None:
    rows = [{"id": "case_616255", "dimension_key": "dismissal"}]
    result = verify_id_formats(rows, kind="precedents")
    assert result.ok
    assert result.rejected == []


def test_verify_id_format_precedents_fail() -> None:
    rows = [{"id": "wrong-format", "dimension_key": "dismissal"}]
    result = verify_id_formats(rows, kind="precedents")
    assert not result.ok
    assert result.rejected[0]["reason"] == "id format mismatch (expected ^case_\\d+$)"


def test_verify_id_format_stat_pass() -> None:
    rows = [{"id": "stat-dismissal_arrears-2025"}]
    result = verify_id_formats(rows, kind="stat")
    assert result.ok


def test_verify_id_format_standard_pass() -> None:
    rows = [{"id": "std-labor_regular-wage-001"}]
    result = verify_id_formats(rows, kind="standard")
    assert result.ok


def test_verify_dedupe_precedents_by_case_no() -> None:
    rows = [
        {"id": "case_1", "case_no": "2024나1234"},
        {"id": "case_2", "case_no": "2024나1234"},
    ]
    result = verify_dedupe(rows, kind="precedents")
    assert not result.ok
    assert len(result.rejected) == 1


def test_verify_dim_floor_precedents() -> None:
    rows = [
        {"id": "case_1", "dimension_key": "dismissal"},
        {"id": "case_2", "dimension_key": "wage_weekly_rest"},
    ]
    result = verify_dim_floor(rows, kind="precedents")
    assert not result.ok
    missing = {d["dim"] for d in result.failures}
    assert "annual_leave" in missing
    assert "probation" in missing


def test_verify_dim_floor_stat_excludes_absent_dims() -> None:
    rows = [
        {"id": f"stat-wage_weekly_rest-202{i}", "dimension_key": "wage_weekly_rest", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    rows += [
        {"id": f"stat-annual_leave-202{i}", "dimension_key": "annual_leave", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    rows += [
        {"id": f"stat-contract_period-202{i}", "dimension_key": "contract_period", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    rows += [
        {"id": f"stat-social_insurance-202{i}", "dimension_key": "social_insurance", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    rows += [
        {"id": f"stat-severance_pay-202{i}", "dimension_key": "severance_pay", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    rows += [
        {"id": f"stat-dismissal-202{i}", "dimension_key": "dismissal", "year": 2020+i, "industry": "전산업"}
        for i in range(3)
    ]
    result = verify_dim_floor(rows, kind="stat")
    assert result.ok, result.failures
