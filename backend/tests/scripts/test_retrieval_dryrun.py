from __future__ import annotations

from scripts.retrieval_dryrun import _DIM_SAMPLE_CLAUSES, run_dryrun


def test_sample_clauses_cover_all_dimensions() -> None:
    from app.domain.constants import DIMENSION_META

    assert set(_DIM_SAMPLE_CLAUSES.keys()) == set(DIMENSION_META.keys())


def test_retrieval_dryrun_hit_rate_meets_g8() -> None:
    """G-8: standard·precedent·stat 모두 top1 hit 비율 >= 90%."""
    result = run_dryrun()
    assert result["min_hit_rate"] >= 0.9, result
