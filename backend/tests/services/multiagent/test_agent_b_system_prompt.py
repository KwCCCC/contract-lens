from app.services.multiagent.agent_b import SYSTEM_PROMPT_B


def test_system_prompt_mentions_narrative_types():
    assert "distribution" in SYSTEM_PROMPT_B
    assert "prevalence" in SYSTEM_PROMPT_B
    assert "risk" in SYSTEM_PROMPT_B


def test_system_prompt_forbids_placeholder():
    assert "X%" in SYSTEM_PROMPT_B  # 룰에 X% 금지 명시
    assert "placeholder" in SYSTEM_PROMPT_B or "그대로" in SYSTEM_PROMPT_B


def test_system_prompt_fallback_text():
    assert "통계 자료 부족" in SYSTEM_PROMPT_B
