# 분석 페이지 리디자인 — Agentic Loop 가시화

## 1. 배경과 동기

분석 페이지(`frontend/src/features/analyze/`)는 사용자가 계약서 분석 중 30초가량 보는 화면이고, 해커톤 데모에서 심사위원이 파이프라인 동작을 확인하는 핵심 화면이다. 현재 페이지의 문제:

- comparing 단계에서만 화면이 채워지고, 그 앞 단계(parsing·extracting·retrieving)는 stage rail만 보여 휑하다.
- 에이전트 message의 raw 필드(`..._text`, JSON 덤프)가 사용자에게 그대로 노출된다.
- "MULTI-AGENT TOPOLOGY · CELL 2 OF 5" 같은 장식 텍스트가 의미 없이 자리를 차지한다.
- 셀 페이저(1~12 칩)는 선택 불가능하고, 조항이 병렬 분석되며 `active_cell_index`가 계속 튀어 시선이 멀미난다.
- parsing / extract / classify / Analyzer A / Judge / Verifier 등 내부 용어가 그대로 노출돼 사용자가 의미를 모른다.
- 토폴로지 SVG에서 Analyzer A/B 노드 간격이 좁아 라벨이 겹친다.

추가로, 백엔드 파이프라인을 Agentic Loop 기준(판단·행동·검증·개선 구조 / 흐름의 논리성 / 기술 접근의 구체성)으로 감사한 결과 **파이프라인은 이미 agentic loop 구조**임을 확인했다. 문제는 구조가 아니라 그 loop이 UI에 드러나지 않는다는 것이다. 특히 검증 실패 시 도는 개선(rewrite) loop은 SSE 이벤트 자체가 없어 완전히 비가시 상태다.

## 2. 목표와 범위

### 목표

- 분석 페이지를 "고정 슬롯 컨베이어" 구조로 재설계해 모든 파이프라인 단계가 화면에 드러나게 한다.
- comparing 단계에서 4개 에이전트의 협업을 행동 → 판단 → 검증 → 개선 loop으로 가시화한다.
- 개선(rewrite) loop을 SSE 이벤트로 노출해 화면에 명시한다.
- 내부 용어를 사용자 친화적 한국어 표시 라벨로 바꾼다. 코드 식별자는 변경하지 않는다.
- raw 필드 노출 제거, 셀 페이저 폐기.

### 범위에 포함

- `frontend/src/features/analyze/` 전체 재구성.
- 백엔드: SSE 이벤트 2종 추가(verdict, rewrite) + `MultiAgentBroadcaster` 메서드 2개 + `orchestrator.py`의 rewrite loop에서 emit.
- 프론트 SSE 수신 계층(`api/events.ts`, `api/events.zod.ts`, `features/analyze/sseMapper.ts`, `agentState.ts`, `state.ts`) 신규 이벤트 반영.

### 범위에서 제외 (별도 spec)

- 랜딩 헤더에 추가할 제품 기능 소개 페이지. 별개 라우트·별개 화면이므로 본 작업 종료 후 별도 brainstorming으로 진행한다.
- 리포트 페이지(`features/report/`) 디자인. 분석 완료 후 화면은 본 작업 범위 밖이다.
- 파이프라인의 처리 로직·에이전트 프롬프트·RAG 구성 변경. 백엔드는 SSE 이벤트 추가만 한다.

## 3. 전체 구조 — 고정 슬롯 컨베이어

분석 페이지의 본문은 "고정 슬롯 컨베이어"다.

- **고정 슬롯**: 화면 가운데에 못박힌 영역. 위치가 절대 움직이지 않는 무대.
- **완료 더미**: 슬롯 왼쪽. 끝난 단계 카드들이 작고 흐릿하게 쌓인다.
- **대기 더미**: 슬롯 오른쪽. 남은 단계 카드들이 작고 더 흐릿하게(멀수록 더) 놓인다.
- **화살표**: 카드 사이를 잇는다. 진행 중 슬롯으로 들어가는 화살표만 강조색.
- **전환**: 단계가 끝나면 슬롯 안 카드가 작아지며 왼쪽으로 빠져 완료 더미에 합류하고, 다음 카드가 오른쪽에서 슬롯으로 커지며 진입한다. 약 0.3~0.4s. 슬롯 자체는 움직이지 않으므로 디테일을 읽는 시선이 흔들리지 않는다.

레일은 사용자 친화적 단계 단위로 표시한다. 내부 `JobStage`와의 매핑:

| 표시 단계 | 매핑되는 `JobStage` | 슬롯 콘텐츠 |
|---|---|---|
| 준비 중 | `queued`, `format_conversion`, `validate_post_conversion` | 접힌 칩 하나 (현재 PrepChip 계승) |
| 문서 읽기 | `parsing` | Document Parse — 페이지·표·조항 인식 |
| 항목 추출 | `extracting` | Information Extract — 정형 항목 추출 + 개인정보 보호 |
| 근거 매칭 | `classifying`, `retrieving` | RAG — 표준·통계·판례·법령 검색, 출처 누적 |
| 표준·판례 대조 | `comparing` | 마스터-디테일 + Agentic Loop (§5) |
| 리포트 정리 | `assembling` | Solar Pro 3 — 비교 리포트 조립 |
| 분석 완료 | `done` | 리포트 페이지로 전환 |

`classifying`과 `retrieving`은 사용자 관점에서 "근거를 모으는 한 가지 일"이므로 표시 단계 하나로 묶는다. `JobStage` enum 값과 백엔드 emit은 변경하지 않고, 프론트에서 그룹핑만 한다.

## 4. 단계별 슬롯 콘텐츠

각 슬롯 카드는 동일한 디자인 언어(globals.css의 흰 카드·slate 보더·eyebrow·subtrail)를 쓴다. 단계마다 콘텐츠가 다르다.

- **문서 읽기**: 페이지 썸네일이 인식되며 채워진다. `subtrail`로 하위 진행(페이지 레이아웃 인식 N/M, 표 구조 추출 N개, 조항 경계 분할 N개 발견). 기술 배지 "Upstage Document Parse".
- **항목 추출**: "계약 핵심 항목을 정형 데이터로 뽑는 중" 안내 + 개인정보 보호 박스 — "개인정보를 가린 뒤 분석을 진행합니다", 마스킹 후 리포트 생성 시 복원 고지, 보호 대상 종류 칩(이름·주소·연락처·주민번호). 기술 배지 "Upstage Information Extract".
  - 근거: PII 마스킹은 `analyze.py`에서 `pre_mask_for_external_many`로 extract와 classify 사이에 수행된다. 별도 `JobStage`가 아니므로 "항목 추출" 슬롯 안에서 보여준다.
  - 제약: 현재 SSE 스트림은 추출된 계약 필드 값이나 PII 개수를 싣지 않는다(§6은 백엔드 변경을 verdict/rewrite 이벤트로 한정). 따라서 이 슬롯은 실시간 수치 없이 정적 안내 카피로 개인정보 보호 과정을 알린다. 라이브 PII 개수가 필요하면 별도 SSE 이벤트 추가가 필요하며 이는 별도 결정 사항이다.
- **근거 매칭**: `subtrail`로 조항 토픽 분류·근거 검색 진행. 출처 칩이 누적된다(표준계약서·판례·업종 통계·법령, +N). 기술 배지 "RAG · Chroma + BM25".
- **표준·판례 대조**: §5 참조.
- **리포트 정리**: `subtrail`로 위험도별 정렬·4단 비교 구성·한국어 해설 생성 진행. 기술 배지 "Solar Pro 3".

기술 배지(Document Parse / Information Extract / RAG / Solar Pro 3)는 어떤 기술이 어느 단계에서 도는지 드러내기 위한 것이다 — Agentic Loop 기준 3.3(기술 접근의 구체성)의 가시화.

## 5. 표준·판례 대조 단계 — 마스터-디테일 + Agentic Loop

대조 단계 슬롯은 마스터-디테일 레이아웃이다.

- **마스터(조항 리스트)**: 슬롯 왼쪽. 12개 조항의 안정된 리스트. 상태 점(완료/검토 중/대기)과, 검증에서 걸려 개선 loop을 돈 조항은 `!` 표시. 자동 점프 없음 — 사용자가 누를 때만 선택이 바뀐다. 기본 선택은 가장 최근 완료된 조항. 셀 페이저(자동 전환)를 폐기하고 이 리스트가 내비게이션을 대신한다.
- **디테일(loop 패널)**: 슬롯 오른쪽. 선택한 조항의 검토 과정이 Agentic Loop으로 펼쳐진다.

### 5.1 loop 토폴로지

디테일 패널 상단의 미니 그래프. 현재 `Topology.tsx`를 계승하되:

- 노드 4개: 기준 검토 / 사례 검토(왼쪽, 병렬, 간격 충분히 벌림) → 종합 검토(가운데) → 표현 점검(오른쪽).
- 종합 검토 → 표현 점검에서 종합 검토로 되돌아가는 개선(rewrite) 엣지를 추가한다. 평소엔 흐릿, rewrite 발생 시 강조.
- 노드 아래 loop 역할 라벨: 행동 / 판단 / 검증 / 개선.
- "MULTI-AGENT TOPOLOGY · CELL N OF M" eyebrow 텍스트는 제거하고, "표준·판례 대조" + 조항 진행("제N조 검토 · 경과 Ns · 4 에이전트")만 남긴다.

### 5.2 loop 대화 피드

디테일 패널 본문. 선택한 조항에 대한 4개 에이전트의 발화를 시간순으로 보여준다. 각 발화는 `msg-row`/`bubble` 디자인을 쓰고, `bubble-head`에 **loop 역할 태그**를 단다:

- 행동 — 기준 검토·사례 검토(Analyzer A/B). RAG 검색 횟수를 부가 표시.
- 판단 — 종합 검토(Judge).
- 검증 — 표현 점검(Verifier). rule engine 검사임을 역할 라벨로 명시. verdict 배지(통과/재작성 요청).
- 개선 — 종합 검토가 검증 지적을 반영해 재작성(rewrite_judge). 개선 발화 앞에 구분선("개선 — 검증 지적을 반영해 다시 작성").

검증 한 번에 통과한 조항은 행동·행동·판단·검증 4발화로 끝난다. 검증에서 걸린 조항은 행동·행동·판단(초안)·검증(재작성 요청)·개선(재작성)·검증(통과) 순으로 전체 loop이 대화로 드러난다. 발화별 행동/판단/검증/개선 태그가 곧 Agentic Loop 기준 3.1의 시각화다.

### 5.3 raw 필드 제거

현재 `AgentBubble`의 `MessageBody`는 `summary`/`recommendation`이 없으면 `JSON.stringify(body)`를 `<pre>`로 덤프한다. 새 대화 피드는 각 에이전트의 message body에서 사람이 읽을 텍스트 필드만 골라 렌더한다. 알 수 없는 형태의 body는 발화를 비워두거나 "결과 정리 중" 플레이스홀더로 둔다 — raw JSON은 절대 노출하지 않는다.

## 6. 백엔드 변경 — 개선 loop 가시화

`orchestrator.py`의 `compare_cell_multi`는 `ver_out.verdict == "rewrite"`일 때 `rewrite_judge`로 되돌아가 재검증하는 closed loop을 이미 갖고 있다(최대 2회). 그러나 `MultiAgentBroadcaster`에는 verdict나 rewrite를 알리는 메서드가 없어 이 loop이 SSE로 전혀 나가지 않는다.

추가할 것:

- **SSE 이벤트 2종** (`app/sse/events.py`):
  - `AgentVerdictEvent` — `cell_id`, `verdict`(`pass`|`rewrite`|`fail`), `flags`(검증 지적 라벨 배열).
  - `AgentRewriteEvent` — `cell_id`, `attempt`(개선 회차, 1부터).
- **`MultiAgentBroadcaster` 메서드 2개** (`app/services/multiagent/sse.py`): `agent_verdict(...)`, `agent_rewrite_started(...)`.
- **`orchestrator.py` emit**: Verifier 결과가 나올 때마다 `agent_verdict`, rewrite로 진입할 때 `agent_rewrite_started`를 호출한다.

이 외 백엔드 변경은 없다. 에이전트 로직·프롬프트·RAG·rewrite 횟수 한도는 그대로다.

프론트는 신규 이벤트를 `events.zod.ts` 스키마에 추가하고, `sseMapper.ts`에서 `AnalyzeEvent`로 변환하고, `agentState.ts`의 `CellSlice`/`AgentSlice`에 verdict·rewrite 상태를 반영한다. 대화 피드는 이 상태로 검증 배지와 개선 발화를 렌더한다.

## 7. 컴포넌트 구조

기존 단위가 한 파일에 여러 책임을 안고 있어(`ComparingDeluxe`가 토폴로지·페이저·버블·푸터를 모두 포함) 재구성하면서 경계를 다시 긋는다.

- `AnalyzePage.tsx` — 상태 분기 유지. 본문을 `StageConveyor`로 교체.
- `StageConveyor.tsx` (신규) — 완료 더미 / 고정 슬롯 / 대기 더미 + 화살표 + 슬라이드 전환. 표시 단계 ↔ `JobStage` 매핑을 가진다.
- `slots/DocumentReadingSlot.tsx`, `slots/ExtractionSlot.tsx`, `slots/EvidenceMatchingSlot.tsx`, `slots/ReportAssemblySlot.tsx` (신규) — §4의 단계별 슬롯 콘텐츠. 각 슬롯은 자기 단계의 progress 데이터만 입력으로 받는다.
- `slots/ComparingSlot.tsx` (신규) — 마스터-디테일 컨테이너.
  - `ClauseList.tsx` (신규) — 마스터. 안정 리스트, 선택 상태 관리, 자동 점프 없음.
  - `ClauseLoopDetail.tsx` (신규) — 디테일. 선택 조항의 loop 토폴로지 + 대화 피드.
  - `LoopTopology.tsx` (`Topology.tsx` 계승) — 4노드 그래프 + 개선 엣지.
  - `LoopConversation.tsx` (`AgentBubble.tsx` 계승) — loop 역할 태그 대화 피드, raw 필드 제거.
- 폐기: `CellPager.tsx`, `StageProgress.tsx`(컨베이어로 대체), `ComparingDeluxe.tsx`(슬롯 구조로 분해).
- `i18n/stage-labels.ts` — 표시 단계 라벨 갱신. 에이전트 표시 라벨·loop 역할 라벨은 `i18n`에 신규 파일로 둔다. 코드 식별자(`a`/`b`/`judge`/`verifier`, `JobStage` 값)는 변경하지 않는다 — 표시 라벨만 i18n 계층에서 매핑한다.

각 슬롯 컴포넌트는 자기 단계 데이터만 의존하고 독립적으로 테스트 가능하다.

## 8. 상태·엣지 케이스

`AnalyzePage`의 기존 상태 분기(`reconnecting`, `reconnect-fail`, `cancelled`, `failed`, `gone`, `tier1_fake`, `opt_in_*`)는 그대로 유지한다. 컨베이어는 `streaming`/`cancel_requested` 상태에서만 본문으로 쓰인다.

- catch-up(재연결) 중에는 컨베이어를 그릴 데이터가 부족할 수 있다 — 기존 `ReconnectingSpinner` 흐름 유지.
- `tier1_fake`(캐시 히트 가짜 스트림)도 컨베이어를 쓰되, 대조 단계의 마스터-디테일은 가짜 데이터로 채워지므로 단순화된 형태여도 된다 — 구현 단계에서 확정.
- 조항 0개로 분석이 끝나는 경우(`no_clauses`)는 기존 에러 화면 유지.

## 9. 디자인 토큰

전부 `frontend/src/globals.css`의 기존 토큰을 쓴다 — Pretendard, slate 팔레트, navy `#0F172A`, 에이전트 아바타 색(`a` `#075985` / `b` `#047857` / `judge` `#0F172A` / `verifier` `#A16207`), `topology`/`bubble`/`subtrail`/`eyebrow` 스타일. 아이콘은 SVG만 쓴다(AI 보라/핑크 그라데이션 배제). loop 역할 태그 색: 행동 `#0369A1` / 판단 `#0F172A` / 검증 `#A16207` / 개선 `#D97706`.

## 10. 테스트

- 컨베이어 단계 전환 — 단계 진입 시 카드가 슬롯으로/슬롯에서 이동하는지.
- 표시 단계 ↔ `JobStage` 매핑 — `classifying`/`retrieving`이 "근거 매칭" 하나로 묶이는지.
- 마스터-디테일 — 조항 리스트가 자동 점프하지 않는지, 선택 시 디테일이 바뀌는지.
- loop 대화 피드 — 검증 통과 조항과 개선 loop을 돈 조항의 발화 순서가 각각 맞는지, raw JSON이 노출되지 않는지.
- 신규 SSE 이벤트 — `AgentVerdictEvent`/`AgentRewriteEvent`가 `agentState`에 반영되고 검증 배지·개선 발화로 렌더되는지.
- 백엔드 — `orchestrator.py`의 rewrite loop이 verdict·rewrite 이벤트를 emit하는지.

기존 `frontend/src/features/analyze/__tests__` 및 e2e 테스트 중 폐기 컴포넌트(`CellPager` 등)에 묶인 것은 신규 구조에 맞게 다시 쓴다.
