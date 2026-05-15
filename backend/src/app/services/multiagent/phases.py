from __future__ import annotations

import textwrap

from app.services.multiagent.loop import Phase

ANALYZER_A_PHASES: list[Phase] = [
    Phase(
        id="search",
        label="표준 인용 검색",
        tools=["lookup_standard_clause"],
        max_turns=3,
        manual=(
            "이번 phase 목표: cell.clause_text 가 어떤 표준조항을 다루는지 lookup_standard_clause 로 1~2회 검색.\n"
            "- 검색어는 cell.dimension_keys 와 본문 핵심 단어 조합 (예: '연차휴가 표준').\n"
            "- 결과로 받은 표준 후보 1~2개를 다음 phase 에서 활용할 수 있게 머릿속에 보관.\n"
            "- 이번 phase 에서 submit_analyzer_a 호출 금지. 검색만."
        ),
    ),
    Phase(
        id="match",
        label="조항 매칭",
        tools=["lookup_standard_section"],
        max_turns=3,
        manual=(
            "이번 phase 목표: 직전 phase 에서 찾은 표준 후보 중 가장 적합한 section_id 를 lookup_standard_section 으로 정확히 가져옴.\n"
            "- 정확한 section_id 가 standard_quote 의 출처가 됨.\n"
            "- 이번 phase 에서 submit_analyzer_a 호출 금지."
        ),
    ),
    Phase(
        id="diff",
        label="본문과 diff 분석",
        tools=[],
        max_turns=2,
        manual=(
            "이번 phase 목표: cell.clause_text 와 가져온 표준 본문 사이의 차이점 추출 (도구 없이 본인 추론만 사용).\n"
            "- 먼저 본문이 표준과 실질적으로 같은지 본다. 같으면 diff='실질적 차이 없음'.\n"
            "- 실제 차이가 있을 때만 1~2 문장 (150자 이내). 법정 사항 미재기술·용어 차이는 차이 아님.\n"
            "- '위법', '무효' 같은 단정 금지. '표준 대비 ... 누락', '표준은 ..., 본문은 ...' 형태.\n"
            "- 이번 phase 에서 submit_analyzer_a 호출 금지."
        ),
    ),
    Phase(
        id="conclude",
        label="결론 도출",
        tools=["submit_analyzer_a"],
        max_turns=4,
        manual=(
            "이번 phase 목표: submit_analyzer_a 를 *반드시* 1회 호출해 결론 제출.\n"
            "- 인자: standard_ref (표준 출처 id), standard_quote (본문 그대로 발췌, 1~2 문장),\n"
            "        diff (직전 phase 의 차이 요약, 150자), rationale (왜 이 표준과 비교했는지, 150자).\n"
            "- args 를 다른 객체로 wrapping 금지. {standard_ref, standard_quote, diff, rationale} 4개 키만.\n"
            "- 이 phase 에서 호출 안 하면 graceful stop 으로 강제됨."
        ),
    ),
]

ANALYZER_B_PHASES: list[Phase] = [
    Phase(
        id="search_stat",
        label="통계 표본 조회",
        tools=["lookup_statistics"],
        max_turns=3,
        manual=(
            "이번 phase 목표: cell.dimension_keys 기반으로 lookup_statistics 1~2회 호출해 sample_size, sample_match_pct 같은 통계 수치 확보.\n"
            "- 통계가 없는 dimension 도 있음 → 그땐 sample_size=0, sample_match_pct=0 사용 예정.\n"
            "- submit_analyzer_b 호출 금지."
        ),
    ),
    Phase(
        id="search_case_law",
        label="판례 검색",
        tools=["lookup_case_law", "lookup_case_by_id"],
        max_turns=5,
        manual=(
            "이번 phase 목표: 관련 판례 1~3건 확보. lookup_case_law 로 후보 검색 → 흥미로운 case_no 가 보이면 lookup_case_by_id 로 상세 확인.\n"
            "- case_no 는 fixture 에 실제 존재하는 것만 사용. 추측·생성 금지.\n"
            "- 못 찾으면 빈 list 로 둘 예정. submit 시 cited_cases=[].\n"
            "- submit_analyzer_b 호출 금지."
        ),
    ),
    Phase(
        id="compose",
        label="통계·판례 시각 분리 초안",
        tools=[],
        max_turns=3,
        manual=textwrap.dedent("""\
            이번 phase 목표: 앞 2개 phase 결과를 *두 개의 독립 초안* 으로 분리.

            - stat_rationale 초안 (통계 시각만, 150자 이내):
              * lookup_statistics 결과의 dim 분포·채택률·표본 N
              * '시장의 N%가 ...' / '시장 중앙값 X 대비 ...' / 'N% 분쟁·체불·무효' 같은 표현
              * case_no, 판결 결론 언급 금지
            - precedent_rationale 초안 (판례 시각만, 150자 이내):
              * lookup_case_law 결과의 cited_cases (court, case_no, 판결 요약)
              * '대법원 NNNN다NNN 은 ... 라고 판시' 같은 표현
              * 통계 수치 (%, N) 언급 금지
            - 두 초안은 서로 다른 내용. 같은 문장 복붙 금지.
            - 단정 표현 금지. submit_analyzer_b 호출 금지.
        """),
    ),
    Phase(
        id="conclude",
        label="결론 도출",
        tools=["submit_analyzer_b"],
        max_turns=5,
        manual=textwrap.dedent("""\
            이번 phase 목표: submit_analyzer_b 를 *반드시* 1회 호출.

            - 인자:
              * sample_size (정수)
              * sample_match_pct (실수 0~100)
              * cited_cases (object 배열, 각 원소 = {case_no, relevance}. 최대 3건. 다른 필드 금지)
              * stat_rationale (150자 이내, 통계 시각만)
              * precedent_rationale (150자 이내, 판례 시각만)
            - cited_cases 안에 sample_size 같은 다른 필드 끼워넣기 금지
            - args 를 다른 객체로 wrapping 금지
            - 시스템 프롬프트 의 자기 검증 룰 (case_no 토큰 / 통계 토큰 / 중복) 통과 확인 후 호출
        """),
    ),
]

JUDGE_PHASES: list[Phase] = [
    Phase(
        id="review_a",
        label="법무 의견 검토",
        tools=[],
        max_turns=2,
        manual=(
            "이번 phase 목표: Analyzer A 의 출력 (standard_ref, diff, rationale) 을 도구 없이 본인 추론만으로 검토.\n"
            "- A 의 diff 가 (1) 본문에 실제 근거가 있는지 (없는 내용을 '누락' 이라 하지 않았는지),\n"
            "  (2) 법정 사항 미재기술·용어 차이 같은 '차이 아닌 것' 을 차이로 적지 않았는지 확인.\n"
            "  그런 지적은 기각하고 해당 항목은 green 으로 본다.\n"
            "- submit_judge 호출 금지."
        ),
    ),
    Phase(
        id="review_b",
        label="실무 의견 검토",
        tools=[],
        max_turns=2,
        manual=textwrap.dedent("""\
            이번 phase 목표: Analyzer B 의 출력 (sample_size, sample_match_pct, cited_cases, stat_rationale, precedent_rationale) 을 검토.
            - 통계 수치와 판례가 본문 조항의 dimension 과 일관성 있는지 확인.
            - stat_rationale 에 case_no, precedent_rationale 에 % / N= 같은 cross-pollution 이 있으면 rewrite 권고.
            - submit_judge 호출 금지.
        """),
    ),
    Phase(
        id="lookup_law",
        label="법률 조문 확인",
        tools=["lookup_law_article", "search_law_article"],
        max_turns=4,
        manual=(
            "이번 phase 목표: amber/red 로 판단할 가능성이 있으면 lookup_law_article /\n"
            "search_law_article 로 근거 법조문을 *반드시* 1건 이상 확인. green 만 예상되면 생략 가능.\n"
            "- 확인한 조문은 conclude 의 highlight reason 에 명시할 근거가 된다.\n"
            "- 조문 근거 없이 red/amber 단정 금지.\n"
            "- submit_judge 호출 금지."
        ),
    ),
    Phase(
        id="conclude",
        label="종합 판단 + 권장 도출",
        tools=["submit_judge"],
        max_turns=4,
        manual=(
            "이번 phase 목표: submit_judge 를 *반드시* 1회 호출.\n"
            "- 인자: consensus ('agree'|'partial'|'conflict'), severity ('red'|'amber'|'green'),\n"
            "        summary (100자 이내, 비교 사실 위주, 단정 금지), recommendation (50자 이내, 변호사 상담 권고 가능),\n"
            "        highlights (object 배열, 0~3건. 각 원소는 {text_span, severity, reason}).\n"
            "- highlights[].text_span 은 cell.clause_text 의 substring 그대로 발췌 (paraphrase 금지).\n"
            "  PII placeholder (`<NAME_1>` 등) 도 원형 유지. severity 는 'red'|'amber'|'green'.\n"
            "  reason 은 왜 짚었는지 한 줄 (50자 이내). 위험 근거가 없으면 빈 배열.\n"
            "- severity 가 green 이면 highlights 는 반드시 빈 배열, summary 는 '표준·법에 부합' 취지로.\n"
            "- args 를 다른 객체 (예: {'judge': {...}}) 로 wrapping 금지.\n"
            "- 'consensus, severity, summary, recommendation, highlights' 5개 키만."
        ),
    ),
]

VERIFIER_PHASES: list[Phase] = [
    Phase(
        id="scan_terms",
        label="금지 단어 사전 로드",
        tools=["check_legal_terms"],
        max_turns=2,
        manual=(
            "이번 phase 목표: judge.summary 와 judge.recommendation 텍스트를 check_legal_terms 로 검사.\n"
            "- 결과의 hits 가 비어있으면 다음 phase 로. 비어있지 않으면 verdict='rewrite' 후보.\n"
            "- submit_verifier_verdict 호출 금지."
        ),
    ),
    Phase(
        id="scan_assertions",
        label="비교 사실 외 단정 표현 스캔",
        tools=[],
        max_turns=2,
        manual=(
            "이번 phase 목표: judge.summary 에 '위법', '무효', '처벌', '불법' 같은 *명시적* 단정 표현이 있는지 본인 추론으로 점검.\n"
            "- 모호 표현 ('이상', '경우에 따라') 은 정상. 이걸로 rewrite 요청 금지.\n"
            "- 명시적 금지 단어가 없으면 이 항목 통과. submit_verifier_verdict 호출 금지."
        ),
    ),
    Phase(
        id="validate_cases",
        label="판례 인용 fixture 매칭",
        tools=["validate_case_id"],
        max_turns=3,
        manual=(
            "이번 phase 목표: Analyzer B 가 cited 한 case_no 들을 validate_case_id 로 fixture 검증.\n"
            "- 없는 case_no 가 있으면 verdict='fail' 후보 (단, cited_cases 가 비어있으면 통과).\n"
            "- submit_verifier_verdict 호출 금지."
        ),
    ),
    Phase(
        id="validate_quotes",
        label="표준 인용 fixture 매칭",
        tools=["validate_quote_in_context"],
        max_turns=2,
        manual=(
            "이번 phase 목표: Analyzer A 의 standard_quote 가 standards_top3 어디엔가 substring 으로 존재하는지 validate_quote_in_context 로 확인.\n"
            "- 없으면 verdict='rewrite' 후보. submit_verifier_verdict 호출 금지."
        ),
    ),
    Phase(
        id="validate_grounding",
        label="highlight 본문 grounding·관련성 검증",
        tools=["validate_highlight_grounding"],
        max_turns=3,
        manual=(
            "이번 phase 목표: judge.highlights 의 각 항목을 두 가지로 검증한다.\n"
            "1. grounding (도구): text_span 이 cell.clause_text 에 실제로 존재하는지\n"
            "   validate_highlight_grounding 으로 확인. 본문에 없는 span = 환각.\n"
            "2. relevance (본인 추론): text_span 이 그 highlight 의 reason 이 지적하는\n"
            "   위험과 실제로 관련된 구절인지 판단. 다음은 잘못 가져온 경우다:\n"
            "   - reason 은 '위약금 예정' 을 말하는데 text_span 은 계약 체결\n"
            "     보일러플레이트('...아래와 같이 계약을 체결한다') 를 가리킴\n"
            "   - reason 의 위험 근거가 text_span 이 아니라 다른 문장에 있음\n"
            "   - text_span 이 조항 heading('제N조 (...)') 만 가리켜 위험 근거가 없음\n"
            "- 환각이거나 의도 불일치인 highlight 가 하나라도 있으면 verdict='rewrite' 후보.\n"
            "- highlights 가 비어있으면 통과. submit_verifier_verdict 호출 금지."
        ),
    ),
    Phase(
        id="verdict",
        label="verdict 결정",
        tools=["submit_verifier_verdict"],
        max_turns=4,
        manual=(
            "이번 phase 목표: submit_verifier_verdict 를 *반드시* 1회 호출.\n"
            "- 인자: verdict ('pass'|'rewrite'|'fail'), flags (string 배열, 0~3건).\n"
            "- 본인 flags 에 '법적 기준 미달', '위반' 같은 단정 표현 사용 금지.\n"
            "- args 를 다른 객체로 wrapping 금지."
        ),
    ),
]
