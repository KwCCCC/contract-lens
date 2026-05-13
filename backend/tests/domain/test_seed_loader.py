from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app.domain.seed_loader import (
    load_cases,
    load_standards,
    load_stats,
)
from app.domain.seed_schemas import SeedValidationError


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_load_standards_valid(tmp_path: Path) -> None:
    p = tmp_path / "standard.json"
    _write_json(
        p,
        [
            {
                "id": "s-1",
                "base_id": "base-1",
                "contract_type": "labor_regular",
                "dimension_keys": ["wage_weekly_rest"],
                "title": "임금",
                "text": "월 200만원",
                "source": "https://www.law.go.kr/x",
            },
        ],
    )
    rows = load_standards(p)
    assert len(rows) == 1
    assert rows[0].id == "s-1"


def test_duplicate_id_aborts(tmp_path: Path) -> None:
    p = tmp_path / "standard.json"
    _write_json(
        p,
        [
            {
                "id": "s-1",
                "base_id": "b",
                "contract_type": "labor_regular",
                "dimension_keys": ["wage_weekly_rest"],
                "title": "t",
                "text": "x",
                "source": "https://www.law.go.kr/x",
            },
            {
                "id": "s-1",
                "base_id": "b",
                "contract_type": "labor_regular",
                "dimension_keys": ["wage_weekly_rest"],
                "title": "t",
                "text": "y",
                "source": "https://www.law.go.kr/y",
            },
        ],
    )
    with pytest.raises(SeedValidationError, match="duplicate"):
        load_standards(p)


def test_invalid_source_url_aborts(tmp_path: Path) -> None:
    p = tmp_path / "standard.json"
    _write_json(
        p,
        [
            {
                "id": "s-1",
                "base_id": "b",
                "contract_type": "labor_regular",
                "dimension_keys": ["wage_weekly_rest"],
                "title": "t",
                "text": "x",
                "source": "https://example.com/x",
            },
        ],
    )
    with pytest.raises(SeedValidationError, match="source"):
        load_standards(p)


def test_invalid_dimension_key_aborts(tmp_path: Path) -> None:
    p = tmp_path / "standard.json"
    _write_json(
        p,
        [
            {
                "id": "s-1",
                "base_id": "b",
                "contract_type": "labor_regular",
                "dimension_keys": ["unknown_xyz"],
                "title": "t",
                "text": "x",
                "source": "https://www.law.go.kr/x",
            },
        ],
    )
    with pytest.raises(SeedValidationError):
        load_standards(p)


def test_load_cases_valid(tmp_path: Path) -> None:
    p = tmp_path / "case.json"
    _write_json(
        p,
        [
            {
                "id": "c-1",
                "dimension_key": "penalty_predetermined",
                "court": "대법원",
                "decided_at": "2020-01-01",
                "case_no": "2019다1",
                "summary": "위약 예정 무효",
                "source": "https://www.law.go.kr/x",
            },
        ],
    )
    rows = load_cases(p)
    assert len(rows) == 1


def test_load_stats_valid(tmp_path: Path) -> None:
    p = tmp_path / "stat.json"
    _write_json(
        p,
        [
            {
                "id": "st-1",
                "dimension_key": "probation",
                "industry": "제조업",
                "year": 2024,
                "value": {"average_days": 90},
                "source": "https://kosis.go.kr/x",
            },
        ],
    )
    rows = load_stats(p)
    assert len(rows) == 1


def test_empty_list_aborts(tmp_path: Path) -> None:
    p = tmp_path / "standard.json"
    _write_json(p, [])
    with pytest.raises(SeedValidationError, match="비어"):
        load_standards(p)


def test_malformed_json_aborts(tmp_path: Path) -> None:
    p = tmp_path / "standard.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(SeedValidationError, match="JSON"):
        load_standards(p)
