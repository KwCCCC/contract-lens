from app.services.multiagent.phases import ANALYZER_B_PHASES


def _phase(phase_id: str):
    return next(p for p in ANALYZER_B_PHASES if p.id == phase_id)


def test_compose_phase_mentions_two_rationales():
    manual = _phase("compose").manual
    assert "stat_rationale" in manual
    assert "precedent_rationale" in manual
    assert "독립" in manual


def test_compose_phase_forbids_cross_pollution():
    manual = _phase("compose").manual
    assert "case_no, 판결 결론 언급 금지" in manual
    assert "통계 수치 (%, N) 언급 금지" in manual


def test_conclude_phase_lists_two_rationale_args():
    manual = _phase("conclude").manual
    assert "stat_rationale" in manual
    assert "precedent_rationale" in manual
    assert "submit_analyzer_b" in manual
    assert "1회 호출" in manual


def test_conclude_phase_references_self_verification():
    manual = _phase("conclude").manual
    assert "자기 검증" in manual
