from app.services.multiagent.phases import JUDGE_PHASES


def test_review_b_manual_lists_two_rationales() -> None:
    review_b = next(p for p in JUDGE_PHASES if p.id == "review_b")
    assert "stat_rationale" in review_b.manual
    assert "precedent_rationale" in review_b.manual


def test_review_b_manual_checks_cross_pollution() -> None:
    review_b = next(p for p in JUDGE_PHASES if p.id == "review_b")
    assert "cross-pollution" in review_b.manual or "case_no" in review_b.manual
    assert "rewrite" in review_b.manual
