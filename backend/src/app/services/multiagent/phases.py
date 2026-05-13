from __future__ import annotations

from app.services.multiagent.loop import Phase


ANALYZER_A_PHASES: list[Phase] = [
    Phase(id="search", label="표준 인용 검색", tools=["lookup_standard_clause"], max_turns=2),
    Phase(id="match", label="조항 매칭", tools=["lookup_standard_section"], max_turns=2),
    Phase(id="diff", label="본문과 diff 분석", tools=[], max_turns=2),
    Phase(id="conclude", label="결론 도출", tools=["submit_analyzer_a"], max_turns=2),
]

ANALYZER_B_PHASES: list[Phase] = [
    Phase(id="search_stat", label="통계 표본 조회", tools=["lookup_statistics"], max_turns=2),
    Phase(id="search_case_law", label="판례 검색", tools=["lookup_case_law", "lookup_case_by_id"], max_turns=4),
    Phase(id="compose", label="판례+통계 합산", tools=[], max_turns=3),
    Phase(id="conclude", label="결론 도출", tools=["submit_analyzer_b"], max_turns=3),
]

JUDGE_PHASES: list[Phase] = [
    Phase(id="review_a", label="법무 의견 검토", tools=[], max_turns=1),
    Phase(id="review_b", label="실무 의견 검토", tools=[], max_turns=1),
    Phase(id="lookup_law", label="법률 조문 확인", tools=["lookup_law_article", "search_law_article"], max_turns=3),
    Phase(id="conclude", label="종합 판단 + 권장 도출", tools=["submit_judge"], max_turns=2),
]

VERIFIER_PHASES: list[Phase] = [
    Phase(id="scan_terms", label="금지 단어 사전 로드", tools=["check_legal_terms"], max_turns=2),
    Phase(id="scan_assertions", label="비교 사실 외 단정 표현 스캔", tools=[], max_turns=2),
    Phase(id="validate_cases", label="판례 인용 fixture 매칭", tools=["validate_case_id"], max_turns=3),
    Phase(id="validate_quotes", label="표준 인용 fixture 매칭", tools=["validate_quote_in_context"], max_turns=2),
    Phase(id="verdict", label="verdict 결정", tools=["submit_verifier_verdict"], max_turns=3),
]
