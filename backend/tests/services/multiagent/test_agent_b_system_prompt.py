from app.services.multiagent.agent_b import SYSTEM_PROMPT_B


def test_system_prompt_uses_markdown_headings() -> None:
    assert "# Agent B 시스템 프롬프트" in SYSTEM_PROMPT_B
    assert "## 절대 금지" in SYSTEM_PROMPT_B
    assert "## 출력 분리" in SYSTEM_PROMPT_B
    assert "### stat_rationale" in SYSTEM_PROMPT_B
    assert "### precedent_rationale" in SYSTEM_PROMPT_B
    assert "## 자기 검증" in SYSTEM_PROMPT_B


def test_system_prompt_mentions_narrative_types() -> None:
    assert "distribution" in SYSTEM_PROMPT_B
    assert "prevalence" in SYSTEM_PROMPT_B
    assert "risk" in SYSTEM_PROMPT_B


def test_system_prompt_forbids_placeholder() -> None:
    assert "X%" in SYSTEM_PROMPT_B
    assert "placeholder" in SYSTEM_PROMPT_B


def test_system_prompt_fallback_text() -> None:
    assert "통계 자료 부족" in SYSTEM_PROMPT_B


def test_system_prompt_forbids_cross_pollution() -> None:
    assert "case_no" in SYSTEM_PROMPT_B
    assert "절대 언급 금지" in SYSTEM_PROMPT_B
    assert "%" in SYSTEM_PROMPT_B


def test_system_prompt_self_verification_rule() -> None:
    assert "자기 검증" in SYSTEM_PROMPT_B
    assert "submit 전" in SYSTEM_PROMPT_B or "다시 작성" in SYSTEM_PROMPT_B
