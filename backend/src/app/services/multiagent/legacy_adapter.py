from __future__ import annotations

from typing import Any

from app.services.multiagent.schemas import AnalyzerAOut, AnalyzerBOut, JudgeOut


def to_legacy_output(*, judge_out: JudgeOut, a_out: AnalyzerAOut, b_out: AnalyzerBOut) -> dict[str, Any]:
    cited_str = ", ".join(c.case_no for c in b_out.cited_cases) if b_out.cited_cases else ""
    return {
        "comparable": True,
        "severity": judge_out.severity,
        "summary": judge_out.summary,
        "commentary": judge_out.recommendation,
        "comparisons": {
            "standard": {
                "relevant": True,
                "diff_text": a_out.diff,
                "reason": a_out.rationale,
            },
            "precedent": {
                "relevant": bool(b_out.cited_cases),
                "diff_text": None,
                "reason": (
                    f"{cited_str} - {b_out.precedent_rationale}"
                    if cited_str
                    else b_out.precedent_rationale
                ),
            },
            "stat": {
                "relevant": b_out.sample_size > 0,
                "diff_text": f"{b_out.sample_match_pct:.0f}% (n={b_out.sample_size})",
                "reason": b_out.stat_rationale,
            },
        },
        "highlights": [h.model_dump() for h in judge_out.highlights],
    }
