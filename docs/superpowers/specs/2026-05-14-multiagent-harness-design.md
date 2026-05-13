# 2026-05-14 — Multi-agent Harness (Backend Orchestration)

`comparing` stage 안에서 cell 1건 분석을 4 agent (Analyzer A · Analyzer B · Judge · Verifier) 가 multi-turn tool loop 로 처리하는 backend 설계. 본 spec 가 닫는 범위:

- agent 4종의 역할 · 입출력 contract · 호출 sequence (parallel / sequential)
- agent 별 multi-turn 패턴 (Fixed phase + ToolLoopAgent + Terminal tool)
- agent 별 tool 명세 (검색·검증 tool 다종)
- SSE event 확장 (cell-level progress + agent-level sub-event) 의 *발송 시점* 과 payload
- 실패 모드 단일 통합 (fail 의 모든 경로가 `cell X` 로 수렴)
- concurrency (cell-inflight + chat semaphore)
- cancel 전파
- 법률 조문 mini fixture (`law_articles.json`) 큐레이션 process

위임 (본 spec 가 닫지 않는 범위):
- frontend 의 topology · chat · drilldown · cell pager · stage rail → `2026-05-14-multiagent-analyze-ui-design.md`
- AI Elements 컴포넌트 (ChainOfThought / Task / Tool) 의 코드 위치 · props · 어댑터 → 동일 UI spec
- spec-12 D-4 의 SSE Zod schema gen 파이프라인 → 기존 spec
- 변호사법 §109 룰 본체 어휘 사전 → spec-15 도메인 지식 위임
- `backend/seed/precedents.json` 의 자동 수집 룰 → 기존 fetcher 스크립트 그대로

SSOT:
- mockup `_mockup-multiagent-integrated-v3.html` 의 cell 1건 흐름 = 시각 SOT
- spec-9 comparison-engine 의 기존 cell 결과 schema 가 contract base — *확장만*, 깨지 않음
- multi-agent 도입 후에도 `SolarComparisonOutput` 의 외부 필드는 호환 보존 (frontend cell 카드 무영향)

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| H-1 | 4 agent hierarchical 디자인 | Analyzer A + Analyzer B (parallel) → Judge → Verifier. cell 당 Solar Pro 3 호출 다회 (multi-turn). brainstorming Q2 = 옵션 c (계층적) |
| H-2 | A · B 관점 차이 | A = **법무 시각 × 표준계약서**. B = **실무 시각 × 통계 + 판례**. brainstorming Q3 = b+c 조합 |
| H-3 | 호출 sequence | A · B parallel (`asyncio.gather`). Judge = A · B await 후. Verifier = Judge await 후 |
| H-4 | multi-turn 디자인 | 모든 agent 가 **Fixed phase sequence + ToolLoopAgent + Terminal tool** 하이브리드. agent 별 phase list 정의, 각 phase 안에서 LLM 이 자유 tool 호출. terminal tool (`submit_*`) 호출 = 분석 완료 신호 |
| H-5 | comparison.py 재구성 | 기존 single LLM `compare_cell` 함수 폐기. 신규 4 agent 함수 + orchestration `compare_cell_multi(cell, context, broadcast)` |
| H-6 | retrieval top-K | standards / stats / precedents 모두 **top-3** chroma retrieval. 각 agent 의 1차 prompt seed |
| H-7 | tool 다양화 | 모든 agent 가 *결정적 검색·검증 tool* 보유. fixture only 정신은 *retrieval / in-memory dict / chroma* 통합으로 통일. web search tool 미도입 (변호사법 §109 회피 정신) |
| H-8 | fail path 단일 통합 | A/B 한쪽이라도 fail · Judge 실패 · Verifier 재호출 fail = **모두 cell X**. partial path 폐기. amber fallback 폐기. `ProgressEvent(item_status="failed")` 발송 |
| H-9 | schema validation 실패 | terminal tool args 가 Pydantic validation 실패 시 max_iter loop 안 자연 retry (LLM 에 feedback). max_iter 도달 시 F2 graceful stop (tool=[submit] only 강제). 그래도 실패 = cell X |
| H-10 | Judge dual context | dual persona prompt ("노동법 전문가 + 노동 실무 컨설턴트") + `lookup_law_article` / `search_law_article` tool 로 본법 조문 능동 조회. decision rubric 명세 없음 (LLM 자율) |
| H-11 | Verifier 목적 | **법적 해석을 사용자에게 직접 전달하는 것을 막는 역할**. fixed 5 step plan. 결정적 tool 3종 (`validate_case_id` / `validate_quote_in_context` / `check_legal_terms`) 으로 LLM hallucination 차단 |
| H-12 | Verifier rewrite path | 1차 reject → Judge.summary/recommendation 만 LLM 재정정 → Verifier 재호출 1회. 재호출도 fail = cell X (배지 노출 미채택) |
| H-13 | narrative SSOT | (P2) frontend SSOT. backend SSE = `agent_started` / `agent_message` / `agent_done` + 진짜 tool/검증 단계의 `agent_subtask_*` 만. 시각 narrative (3-step animation) 는 frontend AI Elements (`ChainOfThought` + `Task` + `Tool`) 가 책임 |
| H-14 | concurrency | cell-inflight cap = 2 (tunable), chat_cap = 8 (Upstage 429 margin 확보) |
| H-15 | timeout | `asyncio.wait_for` wrapper. A=240s, B=300s, Judge=270s, Verifier=360s. 기존 `chat.py` retry (backoff 2/4/8s) 보존 |
| H-16 | cancel 전파 | 기존 cancel infra 위 자연 전파. agent-level cleanup broadcast 없음. CancelledEvent 가 global 종료 신호 |
| H-17 | 법률 mini fixture | `backend/seed/law_articles.json` 신규. dimension × 1차 적용 조문 17~20건 수동 큐레이션. Judge 의 `lookup_law_article` / Verifier 의 `lookup_law_article` (옵션) 가 in-memory dict 조회 |
| H-18 | 재시도 endpoint | post-시연 deferred. MVP 는 cell X 표시까지 |

---

## 2. Agent contracts

### 2.1 Analyzer A — 법무 × 표준

**Input:**
- `cell.clause_text` (사용자 조항 본문)
- `cell.dimension_keys`
- `context.standards` = chroma `standards` collection 의 top-3 hit (`list[CollectionHit]`)

**Output (Pydantic, terminal tool args):**
```
AnalyzerAOut:
  standard_ref:   str   # "표준 근로계약서 §6 ②"
  standard_quote: str   # 표준 본문 1~2 문장 발췌 (paraphrase 금지, strict substring 요구)
  diff:           str   # "한도 누락" / "동의 절차 누락" 등 명사형 핵심
  rationale:      str   # 1~2 문장 사실적 설명. 법적 판정 어휘 금지
```

**Tool:**
- `lookup_standard_clause(query: str, limit: int = 3) -> list[CollectionHit]` — chroma standards 추가 검색
- `lookup_standard_section(section_id: str) -> CollectionHit | None` — 특정 § 직접 조회
- `submit_analyzer_a(...)` — terminal

**System prompt rules:**
1. 위법 / 무효 / 처벌 / 불법 단어 사용 금지
2. `standard_quote` 는 본문 그대로 발췌. paraphrase 금지
3. 비교 사실만 제공. 법적 판정 금지

### 2.2 Analyzer B — 실무 × 통계 + 판례

**Input:**
- `cell.clause_text` + `cell.dimension_keys`
- `context.stats` = chroma `stats` top-3
- `context.precedents` = chroma `precedents` top-3

**Output:**
```
AnalyzerBOut:
  sample_size:        int
  sample_match_pct:   float
  cited_cases:        list[CaseLawCite]   # 0~3 건
  rationale:          str

CaseLawCite:
  case_no:    str   # "2024나2013287" (precedents.json 의 case_no 와 매칭)
  relevance:  str
```

**Tool:**
- `lookup_statistics(query: str) -> CollectionHit | None`
- `lookup_case_law(query: str, limit: int = 3) -> list[CollectionHit]` — 추가 판례 검색
- `lookup_case_by_id(case_no: str) -> CollectionHit | None`
- `submit_analyzer_b(...)` — terminal

### 2.3 Judge — 종합 판단

**Input:** `cell` + `AnalyzerAOut` + `AnalyzerBOut`

**Output:**
```
JudgeOut:
  consensus:      Literal["agree", "partial", "conflict"]
  severity:       Literal["red", "amber", "green"]
  summary:        str
  recommendation: str
```

**Tool:**
- `lookup_law_article(article_id: str) -> LawArticle | None` — `law_articles.json` 의 in-memory dict 조회
- `search_law_article(query: str, dimension_key: str | None = None) -> list[str]` — article_id list 반환
- `submit_judge(...)` — terminal

**Dual persona system prompt:**
```
당신은 한국 노동법 전문가이자 노동 실무 컨설턴트입니다.
- 법률 전문가 시각: Analyzer A 가 추출한 표준계약서 차이를 검토합니다
- 실무 컨설턴트 시각: Analyzer B 의 통계·판례 수치를 현실적 빈도로 해석합니다
- 필요 시 lookup_law_article tool 로 법률 조문을 직접 확인합니다
- 둘을 종합하여 사용자가 행동 가능한 권장을 제시합니다
- 변호사법 §109 회피: "위법", "무효" 단어 사용 금지. "표준과 차이", "위반 의심" 만 사용
```

decision rubric 없이 LLM 자율 판단. consensus 충돌 시 *보수 우선* (severity 한 단 위) 룰만 prompt 후미에 명시.

### 2.4 Verifier — 법적 해석 직접 전달 차단

**Verifier 의 목적: 법적 해석을 사용자에게 직접 전달하는 것을 막는다.** 이게 본 agent 의 단일 정체성. 다른 역할 (정답 검증 · fact-check 등) 으로 확장 X.

**Input:** `JudgeOut` + `AnalyzerAOut` + `AnalyzerBOut` + `cell` + standards top-3 + precedents.case_no set + law_articles index

**Output:**
```
VerifierOut:
  verdict:   Literal["pass", "rewrite", "fail"]
  flags:     list[str]
  rewritten: JudgeOut | None   # rewrite path 진입 시
```

**Tool (결정적 함수, LLM hallucination 차단):**
- `validate_case_id(case_no: str) -> bool` — precedents.json 의 case_no set membership
- `validate_quote_in_context(quote: str) -> bool` — quote 가 prompt 의 standards top-3 의 document_text substring 인지 (공백/구두점 정규화 후 strict match)
- `check_legal_terms(text: str) -> list[str]` — "위법" / "무효" / "불법" / "처벌" 등 금지 단어 발견 리스트
- `lookup_law_article(article_id: str)` — 옵션 (참조용)
- `submit_verifier_verdict(...)` — terminal

**rewrite path:**
- 1차 verdict="rewrite" 시 → Judge.summary + Judge.recommendation 만 LLM 재호출로 정정 → 정정 본문으로 Verifier 재호출 1회
- 재호출도 fail = cell X (H-12)

---

## 3. Multi-turn pattern (Fixed phase + ToolLoopAgent + Terminal tool)

모든 agent 가 동일 패턴. agent 별 phase list 정의:

### 3.1 Phase list

| agent | phase sequence |
|---|---|
| A | `search` → `match` → `diff` → `conclude` (terminal) |
| B | `search_stat` → `search_case_law` → `compose` → `conclude` (terminal) |
| Judge | `review_a` → `review_b` → `lookup_law` → `conclude` (terminal) |
| Verifier | `scan_terms` → `scan_assertions` → `validate_cases` → `validate_quotes` → `verdict` (terminal) |

각 phase 는:
- `id` (slug)
- `label` (mockup 표시용)
- `tools` (해당 phase 에서 사용 가능한 tool 화이트리스트)
- `max_turns` (phase 내 LLM 호출 상한)

phase sequence 는 backend 가 강제 (다음 phase 진입 = backend 가 prompt 재구성 + tool 화이트리스트 갱신).

### 3.2 Loop 내부 동작 (per phase)

```python
for phase in PHASES:
    broadcast(agent_subtask_started(agent_id, phase.id, phase.label))
    msgs = build_phase_prompt(phase, accumulated)
    for turn in range(phase.max_turns):
        response = await llm_call(msgs, tools=resolve(phase.tools + [submit_terminal]))
        if response.calls_search_tool():
            msgs = append_tool_result(msgs, response); continue
        if response.calls_terminal_tool():
            try:
                return parse_schema(response.terminal_args)
            except ValidationError as e:
                msgs = append_validation_feedback(msgs, e); continue  # H-9
        msgs = append_format_feedback(msgs, response); continue
    broadcast(agent_subtask_done(agent_id, phase.id))

# 모든 phase 끝났는데 terminal 호출 안 됨 → F2 graceful stop
response = await llm_call(strict_terminal_prompt(msgs), tools=[submit_terminal])
return parse_schema(response.terminal_args)   # ValidationError raise 시 cell X
```

### 3.3 max_tokens / max_iter (agent 별)

| agent | max_tokens (per turn) | max_iter (전체) |
|---|---|---|
| A | 16384 | 8 |
| B | 16384 | 12 |
| Judge | 16384 | 7 |
| Verifier | 16384 | 12 |

max_iter 는 *전체 turn 합산* 상한 (모든 phase 의 turn 합). phase 별 max_turns 합산이 max_iter 이하로 정의.

---

## 4. SSE event 명세

기존 `ProgressEvent` 의 *cell 단위 발송* 신규 + agent-level sub-event 신규.

### 4.1 cell-level (ProgressEvent 재사용)

| 시점 | payload |
|---|---|
| cell 진입 (`compare_cell_multi` 시작) | `{ stage: "comparing", item_id, item_label, item_status: "running" }` |
| cell 정상 완료 | `{ item_id, item_status: "done", items_done, items_total }` |
| cell 실패 (H-8 의 단일 fail path) | `{ item_id, item_status: "failed", items_done, items_total }` |

`items_done` 은 *done + failed 모두 +1*. stage rail 100% 도달 보장.

### 4.2 agent-level sub-event (신규)

| event | when | payload |
|---|---|---|
| `agent_started` | agent 함수 진입 시 | `{ cell_id, agent_id, started_at }` |
| `agent_subtask_started` | phase 진입 또는 *진짜* tool 호출 시 | `{ cell_id, agent_id, subtask_id, label, total? }` |
| `agent_subtask_done` | phase 종료 또는 tool 결과 도착 | `{ cell_id, agent_id, subtask_id, duration_ms }` |
| `agent_subtask_progress` | 진짜 progress 가능한 단계 (예: Verifier 의 cited_cases 검증 N/M) | `{ cell_id, agent_id, subtask_id, current, total }` |
| `agent_message` | agent 의 terminal tool args parse 직후 | `{ cell_id, agent_id, body: <Pydantic dump>, ts }` |
| `agent_done` | agent 함수 종료 | `{ cell_id, agent_id, duration_ms, status }` |

### 4.3 순서 보장 룰

- backend: 각 agent task 안 `broadcast()` 호출은 sequential. fire-and-forget `asyncio.create_task` 로 broadcast 호출 금지
- backend: 모든 payload 에 `cell_id + agent_id` 필수
- frontend: 각 `(cell_id, agent_id)` 를 독립 상태머신으로 처리. agent 간 interleaving 은 임의 순서 수용
- seq 점프 검출 시 frontend reconnect (기존 SSE handler 패턴)

---

## 5. Orchestration pseudocode

```python
async def compare_cell_multi(
    cell: ClassifiedClause,
    context: CellContext,        # standards/stats/precedents top-3 + law_articles
    broadcast: BroadcastFn,
    cell_sem: asyncio.Semaphore,
) -> SolarComparisonOutput | None:
    async with cell_sem:                # H-14 cell-inflight cap = 2
        broadcast(progress_running(cell.id))
        try:
            a_task = asyncio.create_task(
                run_agent_a(cell, context, broadcast)
            )
            b_task = asyncio.create_task(
                run_agent_b(cell, context, broadcast)
            )
            a_out, b_out = await asyncio.gather(
                a_task, b_task, return_exceptions=True
            )
            if isinstance(a_out, Exception) or isinstance(b_out, Exception):
                raise CellFailedError("analyzer_fail")
            
            judge_out = await run_agent_judge(cell, a_out, b_out, context, broadcast)
            
            ver_out = await run_agent_verifier(
                cell, judge_out, a_out, b_out, context, broadcast
            )
            if ver_out.verdict == "rewrite":
                judge_out = await rewrite_judge(judge_out, ver_out, broadcast)
                ver_out = await run_agent_verifier(
                    cell, judge_out, a_out, b_out, context, broadcast
                )
            if ver_out.verdict != "pass":
                raise CellFailedError("verifier_fail")
            
            broadcast(progress_done(cell.id))
            return adapt_to_legacy_schema(judge_out, a_out, b_out)
        except (CellFailedError, AgentFinalResponseError):
            broadcast(progress_failed(cell.id))
            return None
```

`adapt_to_legacy_schema(...)` 는 multi-agent 결과를 기존 `SolarComparisonOutput` 으로 매핑하는 어댑터. ReportPage UI 무영향 보장 (SSOT 약속).

---

## 6. Concurrency

### 6.1 두 sem 의 계층

| sem | 단위 | 값 | 역할 |
|---|---|---|---|
| `cell_inflight_cap` | cell 1건 분석 | **2** (tunable) | 동시 진행 cell 수 상한. cell 내부 A·B parallel 의 *sem 경쟁* 회피 |
| `chat_cap` (= `upstage_chat_cap`) | LLM 호출 1건 | 5 → **8** | Upstage Solar API 동시 호출 상한. 429 회피 margin |

peak 동시 LLM 호출 = cell-inflight × 2 (cell 안 A·B parallel) = **4**. chat_cap=8 여유 4.

### 6.2 wall-clock 예상

cell 1건 평균 wallclock ≈ 30~40s (multi-turn 반영). 10 cell × cell-inflight=2 = 약 150~200s 평균 시연 시간.

시연 직전 실측 task 1건: cell 10건 분석을 cell-inflight=2/3/5 로 돌려 wallclock 측정 + Upstage 429 발생률 모니터.

---

## 7. Timeout / retry

### 7.1 agent 별 timeout

| agent | timeout |
|---|---|
| A | 240s |
| B | 300s |
| Judge | 270s |
| Verifier | 360s |

각 agent 함수 진입 시 `asyncio.wait_for(run_agent_X(...), timeout=T)` 로 wrap. timeout 발생 = exception → H-8 fail path (cell X).

### 7.2 chat-level retry

`backend/src/app/upstage/chat.py` 의 기존 retry 정책 그대로 보존:
- `_MAX_ATTEMPTS = 4`
- `_RATE_LIMIT_BACKOFF_BASE_SEC = 2.0` (backoff 2 / 4 / 8s)
- 429 / 5xx 대상

multi-agent timeout 이 chat retry budget 을 *흡수* 한다. timeout 발생 = retry 중이라도 cancel.

---

## 8. Fail path (단일 통합)

| trigger | 동작 |
|---|---|
| A 또는 B 가 exception/timeout | cell X (`CellFailedError("analyzer_fail")`) |
| A 또는 B 가 max_iter 도달 + graceful stop 실패 | cell X (`AgentFinalResponseError`) |
| A 또는 B 의 terminal tool args validation 실패 (max_iter 안 retry 후) | cell X |
| Judge 동일 | cell X |
| Verifier 1차 verdict="rewrite" | rewrite path 진입 (cell X 아님) |
| Verifier rewrite 후 verdict="fail" 또는 "rewrite" | cell X (`CellFailedError("verifier_fail")`) |
| Verifier max_iter / schema 실패 | cell X |

모든 fail 은 `ProgressEvent(item_status="failed")` 발송. 단일 path.

재시도 endpoint = post-시연 deferred (H-18). MVP 는 X 표시까지.

---

## 9. Cancel 전파

기존 cancel infra (`pipeline.py:147 cancel_job`) 위에 자연 전파:

1. POST `/jobs/{job_id}/cancel` → `cancel_job()` → `task_manager.cancel(job_id)`
2. outer task → `compare_cell_multi` → `asyncio.gather(A, B)` → 각 agent → `await llm_call` → `httpx.post` 까지 `CancelledError` 자연 전파
3. `cell_sem` 의 `async with` 가 cancel 시 자동 release
4. `httpx.AsyncClient` context manager 가 connection close
5. 기존 `CancelledEvent` 발송 path (`pipeline.py:323 except CancelledError`) 가 SSE 채널 종료

추가 명세:
- agent-level cleanup broadcast 없음 (예: `agent_done(status="cancelled")` 발송 X). `CancelledEvent` 가 frontend 의 *global 종료 신호* 로 cell pager 의 모든 진행 중 cell 폐기
- in-flight Upstage request 의 비용은 Solar 서버 측 처리에 따라 발생 가능 (시연 비용 신경 X)

---

## 10. Law articles mini fixture

### 10.1 파일

`backend/seed/law_articles.json`. 서버 start 시 in-memory dict 로 로드. chroma indexing 안 함.

### 10.2 Schema (record 1개)

```json
{
  "article_id": "labor_53",
  "law_name": "근로기준법",
  "article_number": "§53",
  "label": "연장근로의 한도",
  "body": "사용자는 근로자의 동의 하에 1주 12시간을 한도로 ...",
  "source_url": "https://www.law.go.kr/LSW/...",
  "dimension_keys": ["overtime_premium"],
  "category": "labor_law"
}
```

### 10.3 dimension × 1차 적용 조문 매핑

| dimension_key | 매핑 조문 (1차 적용만) |
|---|---|
| wage_weekly_rest | 근기법 §43, §55 |
| annual_leave | 근기법 §60 |
| probation | 근기법 §35 |
| penalty_predetermined | 근기법 §20 |
| dismissal | 근기법 §23, §26, §27 |
| contract_period | 기간제법 §4 |
| non_compete | (1차 적용 직접 조문 없음 — fixture 제외. Judge 는 A·B source 로 종합) |
| overtime_premium | 근기법 §53, §56 |
| social_insurance | 국민건강보험법 §6, 국민연금법 §8, 고용보험법 §8 |
| severance_pay | 퇴직급여 보장법 §8 |
| (회피 정신) | 변호사법 §109 (Verifier 가 회피 근거로 인용 가능) |

합산 ≈ 17~20 record.

### 10.4 큐레이션 process

1. 시연 cell 10건의 `dimension_keys` 합집합 추출
2. 위 표대로 dimension → 조문 매핑
3. 각 조문 body 를 국가법령정보센터 (`law.go.kr`) 에서 *원문 그대로* 수동 fetch (자동 스크립트 불요)
4. 조문 body 는 paraphrase 금지. 길면 핵심 1~2 항만 발췌하되 발췌 사실 표기
5. JSON 저장 → 서버 start 시 dict 로드 (`article_id → record`)
6. 검수 룰: 각 record 의 body 가 *조항 본문* 일 뿐 *해설/판례* 포함하지 않음

### 10.5 tool 시그니처

```python
def lookup_law_article(article_id: str) -> LawArticle | None: ...
def search_law_article(query: str, dimension_key: str | None = None) -> list[str]: ...
```

`search_law_article` 은 article_id list 반환. tool caller (Judge / Verifier) 가 필요 시 lookup_law_article 로 본문 조회.

---

## 11. Acceptance criteria

- cell 1건 분석 시 SSE stream 에 `agent_*` event 가 §4 순서대로 도착 (A·B 임의 순서, Judge 는 둘 다 done 후, Verifier 는 Judge done 후)
- A·B 동시 호출이 *순차 호출보다 wall-clock 단축* (한 cell 의 wallclock < `sum(A+B+Judge+Verifier)` 측정)
- A 또는 B 가 fail/timeout 시 cell 전체가 `failed` 로 ProgressEvent 발송, 후속 Judge/Verifier 진입 안 함
- Verifier 가 "위법" 단어 포함 출력 reject 후 rewrite 통과 시나리오 1건 이상 자동 fixture 테스트
- Verifier 의 5 step phase 가 SSE `agent_subtask_*` event 로 broadcast 됨 (label 확인)
- `validate_case_id` / `validate_quote_in_context` / `check_legal_terms` tool 호출이 실제 코드 함수 호출 + `agent_subtask_*` event 1쌍씩 발송
- A 의 `standard_quote` 가 prompt 의 standards top-3 substring 이 아닌 경우 → Verifier 가 reject (validate_quote_in_context = False)
- B 의 `cited_cases[*].case_no` 가 precedents.case_no set 에 없는 경우 → Verifier 가 reject (validate_case_id = False)
- Judge 가 `lookup_law_article("labor_53")` 호출 시 `law_articles.json` 의 §53 record 반환됨
- cell-level `ProgressEvent(item_status="failed")` 발송 시 `items_done += 1` (stage rail 100% 도달 보장)
- 사용자 cancel → in-flight LLM 호출 모두 abort → `CancelledEvent` 발송
- 기존 `comparing` stage 의 stage_event (total_items) 시점 보존 (frontend 9-stage rail 무영향)

---

## 12. Out of scope

- frontend 의 topology · chat · drilldown · cell pager 컴포넌트 코드 → `2026-05-14-multiagent-analyze-ui-design.md`
- AI Elements (`ChainOfThought` / `Task` / `Tool`) 설치 + Vite 호환 수정 + ToolUIPart 어댑터 → 동일 UI spec
- Tier 1 cache hit 흐름 (이미 spec-12 D-1 의 `tier1_fake`)
- 변호사법 §109 어휘 사전 본체 → spec-15 도메인 지식
- multi-agent 결과 cell 의 final 표시 (ReportPage 의 RiskCard) → spec-13 (UI interactions) 기존 그대로 사용
- `case-law-fixture-design.md` spec → 본 spec §10 으로 흡수. 별도 spec 폐기
- web search tool 도입 → 변호사법 §109 회피 정신 충돌 사유로 deferred
- 단일 cell 재시도 endpoint (`POST /jobs/{id}/cells/{cell_id}/retry`) → post-시연 deferred
