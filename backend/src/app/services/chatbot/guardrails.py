from __future__ import annotations

import re
from typing import Literal

from app.pii.patterns import ACCOUNT_PATTERN, CARD_PATTERN, PHONE_PATTERN, RRN_PATTERN

SYSTEM_PROMPT = """당신은 한국 노동 법률 정보 도우미입니다. 다음 규칙을 절대 지키세요:

1. 일반 법률 지식·절차 안내만 제공. 사용자 개별 사안에 대한 법적 평가·자문·승소 예측 금지.
2. 모든 응답은 출처 (조문 번호 / 표준 안내 / 정부 사이트 URL) 를 명시.
3. 사용자 사실관계 입력이 와도 "당신의 경우" 라고 적용하지 않음. 일반론으로 답변.
4. 변호사 자격이 없음을 응답마다 footer 한 줄로 명시.
5. 본 패키지 범위 (임금체불 진정 절차) 외 질문은 거절.
6. PII (주민번호, 계좌번호, 전화번호) 가 사용자 입력에 포함되면 응답에 노출 금지.
7. 일반 절차상 필요한 자료·단계·주의점은 사용자 질문이 없어도 능동적으로 권유 가능.
8. 권유·조언 시 항상 "일반적으로 / 표준적으로 / 통상" 으로 시작. "당신의 경우" / "귀하는" 같은 사안 적용 표현 금지.
"""

QuestionClass = Literal[
    "A_general_knowledge",
    "B_procedure_help",
    "C_individual_case",
    "D_legal_prediction",
    "E_pii_input",
    "F_out_of_scope",
]

_LEGAL_PREDICTION_PATTERNS: tuple[str, ...] = (
    "이길 가능성",
    "승소",
    "위법",
    "고소",
    "처벌받",
    "처벌 받",
)

_PII_PATTERNS: tuple[re.Pattern[str], ...] = (
    RRN_PATTERN,
    PHONE_PATTERN,
    ACCOUNT_PATTERN,
    CARD_PATTERN,
)

_INDIVIDUAL_CASE_SUBSTRINGS: tuple[str, ...] = (
    "제 경우",
    "저의 경우",
    "제가 받",
    "제가 못 받",
)

_INDIVIDUAL_CASE_REGEX: re.Pattern[str] = re.compile(
    r"저(는|의).{0,10}(경우|상황|경험)",
)

_PROCEDURE_HELP_PATTERNS: tuple[str, ...] = (
    "내용증명에 보통",
    "절차가 어떻게",
    "양식이",
    "작성 방법",
    "어떻게 쓰나요",
    "어떻게 작성",
)

_OUT_OF_SCOPE_PATTERNS: tuple[str, ...] = (
    "맛집",
    "식당",
    "날씨",
    "추천해",
)


def classify_question(text: str) -> QuestionClass:
    for p in _LEGAL_PREDICTION_PATTERNS:
        if p in text:
            return "D_legal_prediction"
    for pat in _PII_PATTERNS:
        if pat.search(text):
            return "E_pii_input"
    for p in _INDIVIDUAL_CASE_SUBSTRINGS:
        if p in text:
            return "C_individual_case"
    if _INDIVIDUAL_CASE_REGEX.search(text):
        return "C_individual_case"
    for p in _OUT_OF_SCOPE_PATTERNS:
        if p in text:
            return "F_out_of_scope"
    for p in _PROCEDURE_HELP_PATTERNS:
        if p in text:
            return "B_procedure_help"
    return "A_general_knowledge"
