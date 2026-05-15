# Agent B rationale 분리 — 설계

Multiagent 의 Agent B (stat + precedent 통합 분석 agent) 의 단일 `rationale` 출력을 `stat_rationale` / `precedent_rationale` 두 필드로 분리. 분석 페이지의 시장 통계 박스 / 판례 박스 본문이 동일 텍스트로 보이는 문제 해결.

---

## 1. 목적과 범위

**문제**: Agent B 가 stat + precedent 를 둘 다 lookup 한 후 단일 `rationale` 출력. `legacy_adapter` 가 그 단일 rationale 을 stat / precedent 두 cell 의 `reason` 에 동일 복사 → 시연 화면의 시장 통계 박스 / 판례 박스 본문이 거의 같은 통합 분석 텍스트로 표시되어 사용자가 "통계와 판례 시각이 섞여있다" 라고 보고.

**목적**: Agent B 가 한 호출 안에서 두 시각을 각각 출력하도록 schema + prompt + phase manual 강제. legacy_adapter 가 분리 매핑 → frontend stat 박스 / precedent 박스가 독립적 본문 노출.

**핵심 변경**:
1. `AnalyzerBOut` schema: `rationale` 제거 → `stat_rationale` + `precedent_rationale`
2. `SYSTEM_PROMPT_B` markdown 형식 + 분리 룰 + 자기 검증 룰
3. `ANALYZER_B_PHASES` compose / conclude phase manual 분리 의도
4. `JUDGE_PHASES` review_b phase manual 필드 명세 + cross-pollution 점검
5. `legacy_adapter.to_legacy_output` 매핑 분리

**out of scope**:
- Agent A (표준 분석) 분리
- distribution / similar_cases 합성 로직 (기존 `_assemble_*` 그대로)
- frontend ComparisonRow (기존 그대로 cell.reason 받음)
- multiagent LLM 호출 횟수 변경 (Agent B 1회 유지)
- Verifier (Judge 결과만 보고 b_out 직접 참조 안 함)

---

## 2. 합의된 의사결정

| ID | 결정 |
|---|---|
| D1 | 분리 방식 = AnalyzerBOut schema 두 필드 분리 (Agent B 호출 1회 유지, 출력만 분리) |
| D2 | legacy `rationale` 필드 제거 (extra="forbid", backward compat 없음) |
| D3 | SYSTEM_PROMPT_B markdown 형식 + 자기 검증 룰 (LLM 이 submit 전 cross-pollution 점검) |
| D4 | stat_rationale 에 case_no 토큰 금지 / precedent_rationale 에 통계 토큰 금지 |
| D5 | stat.relevant 룰 강화: `True` 고정 → `sample_size > 0` |

---

## 3. AnalyzerBOut schema 변경

`backend/src/app/services/multiagent/schemas.py:22-27`:

```python
class AnalyzerBOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample_size: int
    sample_match_pct: float
    cited_cases: list[CaseLawCite] = Field(default_factory=list)
    stat_rationale: str       # 통계 시각만, 150자 이내
    precedent_rationale: str  # 판례 시각만, 150자 이내
```

**필드 의미**:
- `stat_rationale`: dim 별 시장 분포·채택률·표본 N 수치 중심. case_no / 판결 결론 절대 언급 금지
- `precedent_rationale`: cited_cases 의 사건 (법원·case_no·판결 결론) 중심. 통계 수치 (%·N) 절대 언급 금지
- 두 rationale 은 서로 독립 — stat 박스만 봐도 의미 완결, precedent 박스만 봐도 의미 완결

---

## 4. SYSTEM_PROMPT_B 변경

`backend/src/app/services/multiagent/agent_b.py:12-24` 를 textwrap.dedent + markdown 형식으로 교체:

```python
import textwrap

SYSTEM_PROMPT_B = textwrap.dedent("""\
    # Agent B 시스템 프롬프트

    당신은 한국 근로계약서 조항을 **실무 통계 + 판례** 시각에서 분석하는 도우미입니다.

    ## 절대 금지

    - 위법 / 무효 / 처벌 / 불법 단어 사용
    - placeholder (X%, N건, ?% 등). 인용할 수치 없으면 `sample_match_pct=0` + `stat_rationale='통계 자료 부족'`
    - cited_cases 의 case_no 추측·생성 (fixture 값만 사용)

    ## 출력 분리 (핵심)

    `stat_rationale` 와 `precedent_rationale` 은 서로 독립. 같은 내용 복붙 금지.

    ### stat_rationale (통계 시각)

    - 시장 분포·채택률·표본 N 수치 중심
    - `dim_guides` 의 `narrative_type` 에 맞춰 서술 각도 분기:
      - `distribution` → "시장 중앙값 60일 대비 30일 길음"
      - `prevalence`  → "전체 근로자의 11.8% 만 이 조항을 채택"
      - `risk`        → "위약금 약정의 78.5% 가 법원에서 효력 인정 받지 못함"
    - `sample_size`, `sample_match_pct` 는 prompt 또는 tool 결과 그대로 인용
    - case_no / 판결 결론 절대 언급 금지
    - 150자 이내

    ### precedent_rationale (판례 시각)

    - `cited_cases` 의 사건 (법원·case_no·판결 결론) 중심
    - 통계 수치 (%·N=·표본 등) 절대 언급 금지
    - 150자 이내
    - `cited_cases` 최대 3건, fixture 의 case_no 만

    ## 자기 검증 (submit 전)

    - `stat_rationale` 에 case_no 토큰 (`다`, `구합`, `나` 등) 포함 → 다시 작성
    - `precedent_rationale` 에 통계 토큰 (`%`, `N=`, `n=`) 포함 → 다시 작성
    - 두 rationale 의 의미 중복 (60% 이상 같은 내용) → 다시 작성
""")
```

**개선점**:
- markdown heading (`#`, `##`, `###`) 으로 섹션 명확
- 절대 금지 / 출력 분리 / 자기 검증 3 블록 구분
- backtick (`stat_rationale`) 으로 schema 필드 강조
- 자기 검증 룰 추가 — LLM 이 submit 전 cross-pollution 자체 점검

---

## 5. ANALYZER_B_PHASES manual 변경

### 5.1 compose phase (`phases.py` 안)

```python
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
```

### 5.2 conclude phase

```python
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
```

---

## 6. JUDGE_PHASES review_b phase 변경

`phases.py:122-132` 의 `review_b` phase manual:

**변경 전**:
```
이번 phase 목표: Analyzer B 의 출력 (sample_size, sample_match_pct, cited_cases, rationale) 을 검토.
- 통계 수치와 판례가 본문 조항의 dimension 과 일관성 있는지 확인.
- submit_judge 호출 금지.
```

**변경 후**:
```
이번 phase 목표: Analyzer B 의 출력 (sample_size, sample_match_pct, cited_cases, stat_rationale, precedent_rationale) 을 검토.
- 통계 수치와 판례가 본문 조항의 dimension 과 일관성 있는지 확인.
- stat_rationale 에 case_no, precedent_rationale 에 % / N= 같은 cross-pollution 이 있으면 rewrite 권고.
- submit_judge 호출 금지.
```

---

## 7. legacy_adapter 매핑 변경

`backend/src/app/services/multiagent/legacy_adapter.py` 의 `to_legacy_output`:

```python
def to_legacy_output(*, judge_out: JudgeOut, a_out: AnalyzerAOut, b_out: AnalyzerBOut) -> dict[str, Any]:
    cited_str = ", ".join(c.case_no for c in b_out.cited_cases) if b_out.cited_cases else ""
    return {
        "comparable": True,
        "severity": judge_out.severity,
        "summary": judge_out.summary,
        "commentary": judge_out.recommendation,
        "comparisons": {
            "standard": {
                "relevant": True,
                "diff_text": a_out.diff,
                "reason": a_out.rationale,
            },
            "precedent": {
                "relevant": bool(b_out.cited_cases),
                "diff_text": None,
                "reason": (
                    f"{cited_str} - {b_out.precedent_rationale}"
                    if cited_str
                    else b_out.precedent_rationale
                ),
            },
            "stat": {
                "relevant": b_out.sample_size > 0,
                "diff_text": f"{b_out.sample_match_pct:.0f}% (n={b_out.sample_size})",
                "reason": b_out.stat_rationale,
            },
        },
        "highlights": [h.model_dump() for h in judge_out.highlights],
    }
```

**핵심 변경**:
1. `stat.reason` ← `b_out.stat_rationale`
2. `precedent.reason` ← `b_out.precedent_rationale` (cited_str prefix 유지)
3. `stat.relevant` ← `b_out.sample_size > 0` (이전 `True` 고정)

---

## 8. 테스트

### 8.1 영향받는 기존 테스트

| 파일 | 변경 |
|---|---|
| `tests/services/multiagent/test_agent_b_*.py` | `AnalyzerBOut(rationale=...)` 사용처 모두 `stat_rationale`, `precedent_rationale` 로 변경 |
| `tests/services/multiagent/test_agent_b_system_prompt.py` | markdown heading + 분리 룰 토큰 검증 |
| `tests/services/multiagent/test_agent_b_prompt.py` | 기존 `dim_guides` 검증 유지 |
| `tests/services/multiagent/test_legacy_adapter*.py` (있으면) | 두 필드 매핑 검증 |

### 8.2 신규 테스트

| 파일 | 검증 |
|---|---|
| `tests/services/multiagent/test_legacy_adapter_split.py` | stat.reason == b_out.stat_rationale / precedent.reason == cited_str + b_out.precedent_rationale / 두 reason 다른 값 |
| `tests/services/multiagent/test_agent_b_system_prompt.py` (확장) | `stat_rationale` / `precedent_rationale` 토큰 + "절대 언급 금지" / 자기 검증 룰 텍스트 존재 |

### 8.3 시연 회귀 (4 sample PDF)

PDF 업로드 → 분석 → 결과:
- stat 박스 본문 ≠ precedent 박스 본문
- stat 박스에 case_no 토큰 (`다`, `구합`, `나`) 0건
- precedent 박스에 % / N= 토큰 0건

---

## 9. DoD

- [ ] `AnalyzerBOut.rationale` 제거, `stat_rationale` / `precedent_rationale` 추가
- [ ] `SYSTEM_PROMPT_B` markdown 형식 + 분리 룰 + 자기 검증 룰 (textwrap.dedent)
- [ ] `ANALYZER_B_PHASES` compose / conclude phase manual 갱신
- [ ] `JUDGE_PHASES` review_b phase manual 갱신
- [ ] `legacy_adapter.to_legacy_output` 매핑 분리
- [ ] 기존 multiagent 테스트 회귀 통과
- [ ] 신규 단위 테스트 통과
- [ ] 4 sample PDF 시연 결과 시연 회귀 통과 (§8.3)

---

## 10. 리스크와 전제

### 10.1 전제

- Agent B 의 LLM (Solar Pro 3) 이 markdown 룰 + 자기 검증을 정직하게 따름 (이전 SYSTEM_PROMPT_B 도 룰 잘 따라옴)
- prebake 된 옛 report 는 본 schema 와 호환 안 됨 → 캐시 비우기로 대응

### 10.2 리스크

- **R1**: LLM 이 두 rationale 에 cross-pollution 출력 → prompt 자기 검증 룰 + 시연 검증으로 mitigation. 1차 시연 결과 보고 prompt 추가 조정 가능
- **R2**: `stat_rationale='통계 자료 부족'` fallback 케이스에서 distribution 박스 노출 — 기존 `_assemble_stat` 의 `dim_distribution_rules` 가 있으면 distribution 합성. cell.reason 짧아도 demo 박스 유지
- **R3**: 기존 prebake/cached report 호환성 — `extra="forbid"` 라 Pydantic validation 실패 가능. 캐시 (`cache_entries`, `reports`, `jobs`) 비우면 됨. 본 plan 의 분석 흐름은 새 schema 만 생성
