"""Sample narrative diff (spec-15 §10.2, §10.5.2).

prebake 출력 reports row 의 risk profile 이 spec-15 §10.2 목표와 일치하는지 검증.
일치 매트릭스:
  sample-1-normal:    overall=low,    carded_clauses>=3, red_count=0, amber_count<=1
  sample-2-warn:      overall=medium, carded_clauses>=5, red_count=0, amber_count>=3
  sample-3-violation: overall=high,   carded_clauses>=6, red_count>=5

iteration ≤3 안에서 일치하지 못하면 운영자 호출 (T2-21 staging).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final


@dataclass(frozen=True)
class ExpectedProfile:
    overall: str
    carded_clauses_min: int
    red_count_min: int = 0
    red_count_max: int = 999
    amber_count_min: int = 0
    amber_count_max: int = 999


EXPECTED: Final[dict[str, ExpectedProfile]] = {
    "sample-1-normal": ExpectedProfile(
        overall="low",
        carded_clauses_min=3,
        red_count_max=0,
        amber_count_max=1,
    ),
    "sample-2-warn": ExpectedProfile(
        overall="medium",
        carded_clauses_min=5,
        red_count_max=0,
        amber_count_min=3,
    ),
    "sample-3-violation": ExpectedProfile(
        overall="high",
        carded_clauses_min=6,
        red_count_min=5,
    ),
    "sample-4-live": ExpectedProfile(
        overall="medium",
        carded_clauses_min=5,
        red_count_max=0,
        amber_count_min=3,
    ),
}


@dataclass
class DiffResult:
    sample_id: str
    expected: ExpectedProfile
    actual_overall: str
    actual_carded: int
    actual_red: int
    actual_amber: int
    mismatches: list[str] = field(default_factory=list)

    def is_aligned(self) -> bool:
        return not self.mismatches


def compute_diff(sample_id: str, actual_report: dict[str, object]) -> DiffResult:
    expected = EXPECTED.get(sample_id)
    if expected is None:
        raise ValueError(f"unknown sample_id: {sample_id}")
    risk_summary = actual_report.get("risk_summary") or {}
    if not isinstance(risk_summary, dict):
        risk_summary = {}
    overall = str(risk_summary.get("overall", risk_summary.get("level", "")))
    clauses = actual_report.get("clauses")
    if not isinstance(clauses, list):
        clauses = []
    carded = len(clauses)
    red = sum(1 for c in clauses if isinstance(c, dict) and c.get("severity") == "red")
    amber = sum(
        1 for c in clauses if isinstance(c, dict) and c.get("severity") == "amber"
    )

    mismatches: list[str] = []
    if overall != expected.overall:
        mismatches.append(f"overall={overall!r} expected={expected.overall!r}")
    if carded < expected.carded_clauses_min:
        mismatches.append(
            f"carded_clauses={carded} expected>={expected.carded_clauses_min}"
        )
    if not (expected.red_count_min <= red <= expected.red_count_max):
        mismatches.append(
            f"red_count={red} expected in [{expected.red_count_min},"
            f"{expected.red_count_max}]"
        )
    if not (expected.amber_count_min <= amber <= expected.amber_count_max):
        mismatches.append(
            f"amber_count={amber} expected in [{expected.amber_count_min},"
            f"{expected.amber_count_max}]"
        )
    return DiffResult(
        sample_id=sample_id,
        expected=expected,
        actual_overall=overall,
        actual_carded=carded,
        actual_red=red,
        actual_amber=amber,
        mismatches=mismatches,
    )


def format_diff_table(results: list[DiffResult]) -> str:
    lines = ["narrative diff (spec-15 §10.2):"]
    for r in results:
        status = "PASS" if r.is_aligned() else "FAIL"
        lines.append(
            f"  [{status}] {r.sample_id}: overall={r.actual_overall} "
            f"carded={r.actual_carded} red={r.actual_red} amber={r.actual_amber}"
        )
        for m in r.mismatches:
            lines.append(f"      - {m}")
    return "\n".join(lines)
