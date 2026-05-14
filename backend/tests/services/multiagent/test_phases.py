from app.services.multiagent.phases import (
    ANALYZER_A_PHASES,
    ANALYZER_B_PHASES,
    JUDGE_PHASES,
    VERIFIER_PHASES,
)


def test_analyzer_a_phases() -> None:
    assert [p.id for p in ANALYZER_A_PHASES] == ["search", "match", "diff", "conclude"]


def test_analyzer_b_phases() -> None:
    assert [p.id for p in ANALYZER_B_PHASES] == ["search_stat", "search_case_law", "compose", "conclude"]


def test_judge_phases() -> None:
    assert [p.id for p in JUDGE_PHASES] == ["review_a", "review_b", "lookup_law", "conclude"]


def test_verifier_phases() -> None:
    assert [p.id for p in VERIFIER_PHASES] == [
        "scan_terms", "scan_assertions", "validate_cases", "validate_quotes",
        "validate_grounding", "verdict",
    ]


def test_max_turns_total_per_agent() -> None:
    assert sum(p.max_turns for p in ANALYZER_A_PHASES) <= 12
    assert sum(p.max_turns for p in ANALYZER_B_PHASES) <= 16
    assert sum(p.max_turns for p in JUDGE_PHASES) <= 12
    assert sum(p.max_turns for p in VERIFIER_PHASES) <= 16
