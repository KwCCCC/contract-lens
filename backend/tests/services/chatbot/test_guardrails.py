from app.services.chatbot.guardrails import SYSTEM_PROMPT, classify_question


def test_system_prompt_contains_all_eight_rules() -> None:
    for n in range(1, 9):
        assert f"{n}." in SYSTEM_PROMPT
    assert "법률 자문" in SYSTEM_PROMPT or "법적 평가" in SYSTEM_PROMPT
    assert "출처" in SYSTEM_PROMPT
    assert "일반적으로" in SYSTEM_PROMPT or "통상" in SYSTEM_PROMPT
    assert "PII" in SYSTEM_PROMPT


def test_classify_general_knowledge() -> None:
    assert classify_question("근로기준법 §36 이 뭔가요?") == "A_general_knowledge"


def test_classify_individual_case() -> None:
    assert classify_question("제 경우 30만 원이 체불인가요?") == "C_individual_case"


def test_classify_legal_prediction() -> None:
    assert classify_question("제가 이길 가능성이 얼마나 되나요?") == "D_legal_prediction"


def test_classify_out_of_scope() -> None:
    assert classify_question("근처 맛집 추천해줘") == "F_out_of_scope"


def test_classify_pii_input_ssn() -> None:
    assert classify_question("저는 900101-1234567 입력했어요") == "E_pii_input"


def test_classify_pii_beats_individual_case() -> None:
    assert classify_question("제 경우 010-1234-5678 알려드릴게요") == "E_pii_input"


def test_classify_general_without_individual_case_pattern() -> None:
    assert classify_question("저는 근로기준법을 모릅니다") == "A_general_knowledge"
