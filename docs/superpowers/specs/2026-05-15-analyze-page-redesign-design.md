# 분석 페이지 리디자인 — 세로 스텝 리스트

## 1. 배경

분석 페이지(`frontend/src/features/analyze/`)는 사용자가 계약서 분석 중 약 30초간 보는 화면이자, 해커톤 데모에서 파이프라인 동작을 보여주는 핵심 화면이다.

직전 리디자인("고정 슬롯 컨베이어")은 16-task + fidelity 갭까지 구현됐으나 UI 디자인 전체가 반려됐다. 반려 지점은 4가지로 좁혀졌다:

- **컨베이어 레이아웃** — 단계가 가로로 늘어선 필름스트립, 현재 단계만 가운데 핀 되는 공간 모델 자체가 헷갈림.
- **comparing 마스터-디테일** — 조항 리스트를 클릭해 대화를 보는 인터랙션.
- **애니메이션 퀄리티** — staggered reveal·컨베이어 슬라이드·타이핑 점 등의 모션 완성도.
- **시각 스타일 마감** — 색·타이포·그림자·아이콘 등 정적 비주얼 마감.

반대로 **단계마다 풍부한 콘텐츠를 보여주는 컨셉**(페이지 썸네일·필드 그리드·PII 박스·출처 칩·에이전트 활동)은 살릴 가치가 있다고 확인했다. 즉 이번 작업은 "다 버리고 단순화"가 아니라 **콘텐츠 밀도는 유지하고 컨테이너·인터랙션·애니메이션·시각 마감을 다시 만드는 것**이다.

백엔드 SSE 이벤트와 프론트 상태 레이어는 직전 작업에서 동작이 검증됐으므로 그대로 둔다.

## 2. 목표와 범위

### 목표

- 가로 컨베이어를 **세로 스텝 리스트**로 교체한다. 완료 단계는 결과 요약 칩으로 접히고, 진행 중 단계만 펼쳐져 풍부한 콘텐츠를 보여준다 — 한 화면에 하나만 시끄럽다.
- comparing 단계의 SVG 토폴로지 + 조항 클릭 마스터-디테일을 폐기하고, 바깥 스텝 리스트와 동일한 "스텝 + 펼침" 패턴을 한 겹 안에 반복하는 구조로 다시 만든다.
- 단계 전환과 진행 상태에 의도적으로 표현적인 애니메이션을 입히되, 정적 비주얼 마감을 spec-11 토큰에 맞춰 다시 잡는다.

### 범위에 포함

- `frontend/src/features/analyze/` 의 **UI 컴포넌트 전면 교체** (§9).
- `frontend/src/i18n/stage-labels.ts` 의 표시 단계 매핑 갱신 (§4).
- `frontend/src/globals.css` — 폐기 컴포넌트의 토큰 제거 + 스텝 리스트·애니메이션 토큰 신규.

### 범위에서 제외

- **백엔드 변경 없음.** SSE 이벤트·broadcaster·orchestrator·파이프라인 전부 그대로.
- **프론트 상태 레이어 변경 없음.** `state.ts`(reducer·`AnalyzeState`·`AnalyzeEvent`), `agentState.ts`(`CellSlice`·`AgentSlice`), `sseMapper.ts`, `useAnalyze.ts`, `useTierOneFakeStream.ts`, `api/sse.ts`, `api/events.zod.ts` 전부 그대로. UI 는 이 레이어가 노출하는 상태를 읽기만 한다.
- 리포트 페이지(`features/report/`)·opt-in 모달·랜딩. 분석 완료 이후 화면은 범위 밖.
- 백엔드가 추가로 emit 할 수 있는 데이터(페이지 수·추출 필드·분류 결과 등 — §10)의 실시간 노출. 별도 결정 사항.

## 3. 전체 구조 — 세로 스텝 리스트

분석 진행 화면의 본문은 세로 스텝 리스트다. Perplexity / ChatGPT Deep Research / Vercel 배포 화면이 쓰는, AI 에이전트 제품에서 검증된 패턴이다.

- **페이지 헤더**: eyebrow(`AI 검토팀 검토 중` + liveblip 도트) + 파일명 h1 + 분석 취소 버튼. `tier1_fake` 상태에서는 취소 버튼을 숨긴다(기존 `PageHead` 의 `tier1` 분기 계승).
- **스텝 리스트**: 6개 표시 단계가 세로로 배열. 각 단계는 좌측 레일(상태 도트 + 연결선) + 우측 본문(단계명 + 상태)으로 구성.
  - **완료 단계**: 접힘. 단계명 옆에 결과 요약 칩 하나(`3페이지 · 표 2개 · 도장 1개`). 레일 연결선은 완료색.
  - **진행 중 단계**: 펼침. 단계명 아래로 리치 디테일 카드가 인라인 확장(§5).
  - **대기 단계**: 접힘. 회색 단계명만.
- 한 시점에 펼쳐지는 단계는 하나다(`comparing` 의 펼침 카드는 내부에 자체 구조를 가진다 — §6). 컨베이어처럼 무대가 가로로 이동하지 않으므로 시선이 흔들리지 않는다.

## 4. 표시 단계 ↔ JobStage 매핑

백엔드 `JobStage` 는 9단계지만 사용자에게는 6개 표시 단계로 묶는다.

| 표시 단계 | 매핑되는 `JobStage` | 펼침 콘텐츠 |
|---|---|---|
| 문서 읽기 | `queued`, `format_conversion`, `validate_post_conversion`, `parsing` | 페이지 썸네일 + subtrail (§5.1) |
| 항목 추출 · 개인정보 보호 | `extracting` | 필드 그리드 + PII 박스 (§5.2) |
| 조항 분류 | `classifying` | 조항별 쟁점 태그 (§5.3) |
| 근거 검색 | `retrieving` | 출처 칩 + 실시간 진행률 (§5.4) |
| 대조 분석 | `comparing` | B 패턴 3섹션 (§6) |
| 리포트 작성 | `assembling` | subtrail (§5.5) |
| (전환) | `done` | 리포트 페이지로 리다이렉트 / opt-in |

직전 설계의 `toDisplayStage` 는 `classifying` + `retrieving` 을 "근거 매칭" 하나로 묶어 5단계였다. 본 설계는 둘을 "조항 분류"·"근거 검색"으로 분리해 6단계로 한다 — 사용자 검토에서 이 분리를 승인했고, 두 단계의 일이 사용자 관점에서 충분히 구분된다. `JobStage` enum 값과 백엔드 emit 은 변경하지 않고 `stage-labels.ts` 의 프론트 그룹핑만 바꾼다. `stage-labels.ts` 의 유일한 소비자였던 `StageConveyor` 가 폐기되므로 이 갱신은 격리돼 있다.

주의: `classifying` 단계는 실행 시간이 매우 짧을 수 있다(조항 분류는 단일/소수 LLM 호출). 그 경우 "조항 분류" 단계가 잠깐 스쳐 지나갈 수 있으나, A+B 콘텐츠(§5.3, §8)는 짧게라도 자기 콘텐츠를 렌더한 뒤 접히면 된다.

## 5. 데이터 부족 단계의 펼침 콘텐츠

`문서 읽기` · `항목 추출` · `조항 분류` · `리포트 작성` 네 단계는 백엔드 SSE 가 단계 진입 신호만 보내고 단계 내부 수치를 주지 않는다. 이 네 단계의 펼침 콘텐츠는 **정적 목업 콘텐츠(고정 샘플 값) + 애니메이션**으로 구성한다.

이는 직전 반려 메모의 "장식적 가짜 데이터" 지적을 **의도적으로 뒤집은 결정**이다. 사용자 검토에서 정교·장식적 콘텐츠 자체는 좋았고 애니메이션·UI/UX 크래프트가 문제였다고 정정했다. 따라서 콘텐츠 밀도는 유지하되:

- 가짜 콘텐츠는 **근로계약 도메인으로 일관**되게 한다(직전 `ExtractionSlot` 의 주택임대차 예시처럼 도메인이 섞이지 않게).
- 실명·주소 등 **PII 성격 필드는 마스킹된 형태(`███`)로만** 렌더한다 — 추출하지도 않은 구체 사실을 지어내지 않고, 동시에 PII 마스킹 과정 자체를 보여준다.
- 비-PII 필드(계약 종류·근무 시작일·월 급여 등)는 도메인상 그럴듯한 샘플 값을 쓴다.

### 5.1 문서 읽기

- 기술 배지: `Upstage Document Parse`. 안내 카피: "페이지 레이아웃과 표·도장을 보존하며 문서를 읽는 중".
- 페이지 썸네일 행 — 작은 페이지 사각형에 텍스트 라인 바, 일부는 표 블록으로 표시. 마지막 페이지는 "인식 중" 상태.
- subtrail 체크리스트 — 페이지 레이아웃 인식 / 표·도장 구조 추출 / 조항 경계 분할.
- 완료 칩: `3페이지 · 표 2개 · 도장 1개`.

### 5.2 항목 추출 · 개인정보 보호

- 기술 배지: `Upstage Information Extract`. 안내 카피: "핵심 항목을 뽑고, 개인정보는 Upstage AI 에 보내기 전 가립니다".
- 필드 그리드 — 계약 종류 · 근무 시작일 · 월 급여(비-PII 샘플 값) / 사용자 · 근로자(`███` 마스킹) / 근무 장소(추출 중).
- PII 박스 — "개인정보 N건을 가린 뒤 분석을 진행합니다" + 마스킹·복원 고지 + 보호 대상 칩(이름·주소·연락처).
- 완료 칩: `핵심 항목 6개 · 개인정보 5건 보호`.

### 5.3 조항 분류

- 기술 배지: `Solar Pro 3`. 안내 카피: "각 조항을 근로기준법 쟁점별로 분류".
- 조항별 쟁점 태그 리스트 — `제5조 → 근로시간·휴게`, `제6조 → 임금`, `제8조 → 위약금 예정` … 일부는 "분류 중", 일부는 "대기".
- 완료 칩: `12개 조항 분류`.

### 5.4 근거 검색

이 단계는 `retrieving` 의 `progress` SSE 가 **실시간 조항별 진행률**(`items_done`/`items_total`)을 준다 — 가짜가 아니다.

- 기술 배지: `RAG · Chroma + BM25`. 안내 카피: "각 조항에 맞는 표준조항·판례·업종 통계·법령을 검색".
- 출처 칩 — 표준계약서 · 판례 · 업종 통계 · 법령(정적).
- 진행률 줄 — `N / 12` (실데이터).
- 완료 칩: `조항별 근거 매칭 완료`.

### 5.5 리포트 작성

- 기술 배지: `Solar Pro 3`. 안내 카피: "12개 조항의 검토 결과를 위험도순으로 묶고 한국어 해설을 답니다".
- subtrail — 위험도별 조항 정렬 / 표준·판례·통계 비교 구성 / 한국어 해설 생성.
- 완료 칩 없음 — 완료 시 `done` 으로 전환되어 리포트 리다이렉트 / opt-in 흐름으로 넘어간다.

## 6. 대조 분석 단계 — B 패턴 + 병렬 3

`comparing` 단계의 펼침 카드는 백엔드에서 실데이터를 받는다:

- `progress` SSE — 조항별 진행률(`items_done`/`items_total`).
- `agent_*` SSE — 조항(cell)마다 4개 에이전트(`a` 기준 검토 / `b` 사례 검토 / `judge` 종합 검토 / `verifier` 표현 점검)의 started·message·done, verdict(pass/rewrite/fail) + flags, rewrite attempt. `agent_message.body` 에 실제 분석가 산출물이 들어있다.

이 데이터는 이미 `agentState.ts` 의 `CellSlice[]` 와 `state.ts` 의 streaming 상태에 누적되어 있다(상태 레이어 변경 없음).

### 6.1 병렬 구조

백엔드 `run_comparing_multi` 는 모든 조항을 `asyncio.gather` 하되 세마포어로 **동시 3개**만 실제 검토한다(`multi_agent_cell_inflight = 3`). `progress` 의 item-start 는 모든 조항이 거의 즉시 뜨지만, `agent_*` 활동은 세마포어를 잡은 3개에서만 발생한다. 따라서 프론트의 `CellSlice` 는 자연히 세 상태로 갈린다:

- **완료** — `status === "done"` (CELL_DONE 수신).
- **검토 중** — 에이전트 중 하나라도 `pending` 이 아님(실제 검토 진행 중, 최대 3개).
- **대기** — CELL_STARTED 됐지만 모든 에이전트가 `pending`(세마포어 대기 중).

### 6.2 펼침 카드 — 3섹션

펼침 카드는 바깥 스텝 리스트와 동일한 "스텝 + 펼침" 패턴을 한 겹 안에 반복한다. 새 메타포가 없다.

- 헤더: `대조 분석` + `N / 12 조항 · 동시 3` + 진행바.
- **완료 섹션**: 완료 조항을 한 줄로 접어 판정 배지와 함께 표시(`제6조 — 임금 · 통과`, `제7조 — 휴게시간 · 재작성 1회 → 통과`). 목록이 길어지면(최대 12개) 최근 N개만 보이고 접기 — 세부는 구현 단계에서.
- **검토 중 섹션**: 검토 중인 조항(최대 3개)을 각각 펼쳐, 4개 에이전트 턴을 상태 아이콘 + 실제 한 줄 출력(`agent_message.body` 에서 사람이 읽을 텍스트 필드만 추출)과 함께 보여준다. `agent_message.body` 가 알 수 없는 형태면 발화를 비우거나 "정리 중" 플레이스홀더 — raw JSON 절대 노출 금지.
- **대기 섹션**: 대기 조항 카운트 한 줄(`제11조, 제12조 — 2개 조항 대기 중`).

### 6.3 tier1_fake fallback

`tier1_fake` 상태(캐시 히트 가짜 스트림)는 `cells` 필드가 없어 `comparing` 단계에서 `cells=[]` 가 전달된다. 이 경우 펼침 카드는 진행률 줄만 표시하는 단순 fallback 으로 둔다(검토 중·대기 섹션 없음).

## 7. 애니메이션

직전 디자인의 애니메이션 퀄리티가 명시적 반려 지점이었고, 사용자는 표현적인 방향("더 세게")을 명시적으로 선택했다. 따라서 분석 페이지는 spec-11 의 "motion 최소"(§4.4 — 페이지 로드 staggered reveal 100ms 만) 기준을 **의도적으로 벗어나는 예외**다. 단 spec-11 §4.4 / §7.3 의 `prefers-reduced-motion` 가드는 그대로 적용된다 — 이 가드 아래에서는 아래 모션이 전부 차단되고 상태 전이만 즉시 반영된다.

### 7.1 진행 중 모션 ("더 세게")

- 활성 펼침 카드 — breathing glow(은은한 box-shadow 호흡).
- 진행바 — 채워짐 + sheen 스윕.
- 진행 숫자 — 증가 시 count-up + 짧은 강조 pop.
- 진행 중 상태 도트 — pulse 링.
- 진행 중 에이전트 출력 텍스트 — shimmer.
- 에이전트/하위 항목 행 — staggered reveal.
- 에이전트 완료 — 체크 pop + 행 플래시.
- 판정 배지 — pop-in.

### 7.2 단계 전환 안무 ("순차 베이턴")

한 단계가 완료되어 접히고 다음 단계가 열리는 순간은 동시 전환이 아니라 순차 안무로 한다:

1. 진행 중 펼침 카드가 접힌다.
2. 완료 도트의 체크가 그려진다(SVG stroke draw).
3. 결과 요약 칩이 pop-in.
4. 레일 연결선이 완료색으로 채워진다(위→아래).
5. 다음 단계 도트가 켜진다(살짝 지연).
6. 다음 단계 펼침 카드가 열린다.

각 비트는 약간씩 스태거된다. 베이턴이 넘어가는 게 느껴지도록.

## 8. 시각 토큰

전부 spec-11 토큰을 쓴다 — Pretendard, ink scale, cta `#0369A1`(`--cta-700`), risk red/amber/green, `shadow-card`/`cardHover`/`popover`, radius 8px, 아이콘은 lucide outline(stroke 1.75).

상태 도트("도트안 2 — 소프트 틴트 채움"). 색은 spec-11 토큰을 참조하고 raw hex 를 박지 않는다:

- **완료** — `riskBg.green` 배경 + `risk.green` 얇은 SVG 체크 stroke. 채도 높은 채움 + 글자 "v" 는 폐기.
- **진행 중** — `cta.700` 채움 + 흰 코어 도트 + pulse 링.
- **대기** — `--muted`(slate-100) 배경 + `ink.400` 작은 코어 도트.

체크 stroke 와 pulse 링은 SVG/CSS 로만 — spec-11 §6 의 outline-only·AI 그라데이션 배제 규약 준수.

폐기되는 globals.css 토큰: conveyor / slot / topology / md-bar / deluxe 계열 전부. 신규: 스텝 리스트 레일·도트·칩, 펼침 카드, §7 애니메이션 keyframe.

## 9. 컴포넌트 구조

`AnalyzePage` 의 상태 분기는 유지하고, `streaming` / `cancel_requested` / `tier1_fake` 의 본문 렌더만 새 컴포넌트로 교체한다. 그 외 상태(idle/uploading 리다이렉트, opt-in, ephemeral, cancelled/failed/gone center 화면, 재연결 스피너)는 그대로 둔다 — 필요 시 spec-11 토큰 정렬만.

### 폐기

`StageConveyor.tsx`, `slots/`(`DocumentReadingSlot`·`ExtractionSlot`·`EvidenceMatchingSlot`·`ComparingSlot`·`ReportAssemblySlot`), `LoopTopology.tsx`, `LoopConversation.tsx`, `ClauseLoopDetail.tsx`, `ClauseList.tsx`.

### 신규

- `StageList.tsx` — 세로 스텝 리스트 컨테이너. 표시 단계 ↔ `JobStage` 매핑(§4)을 가지고, 각 단계의 완료/진행/대기 상태를 판정해 행을 렌더.
- `StageRow.tsx` — 단계 행 하나. 레일(도트 + 연결선) + 본문(단계명 + 완료 칩 또는 펼침 카드). §7.2 단계 전환 안무를 담당.
- 단계별 디테일 컴포넌트 — `문서 읽기`·`항목 추출`·`조항 분류`·`근거 검색`·`리포트 작성` 각각의 펼침 콘텐츠(§5). 각 컴포넌트는 자기 단계 데이터만 입력으로 받고 독립 테스트 가능.
- `ComparingDetail.tsx` — `comparing` 펼침 카드. 완료/검토 중/대기 3섹션(§6). `cells=[]` fallback 포함.
- `ClauseTrace.tsx` — 검토 중 조항 하나의 4-에이전트 트레이스. `ComparingDetail` 의 검토 중 섹션에서 사용.

### 유지

상태 레이어 전부(`state.ts`·`agentState.ts`·`sseMapper.ts`·`useAnalyze.ts`·`useTierOneFakeStream.ts`·`api/sse.ts`·`api/events.zod.ts`), `OptInModal.tsx`·`useOptInGuard.ts`, `AnalyzePage.tsx`(본문 렌더만 `StageList` 로 재배선), `i18n/agent-labels.ts`(4 에이전트·loop 역할 라벨).

## 10. 데이터 출처 명세

UI 가 그리는 각 정보가 실데이터인지 정적 목업인지:

| 정보 | 출처 |
|---|---|
| 단계 전이 / 단계명 | 실데이터 (`stage` SSE) |
| 근거 검색 진행률 `N/12` | 실데이터 (`progress` SSE, `retrieving`) |
| 대조 분석 진행률 `N/12` | 실데이터 (`progress` SSE, `comparing`) |
| 대조 분석 — 조항별 4-에이전트 활동·출력·판정·rewrite | 실데이터 (`agent_*` SSE → `CellSlice`) |
| 문서 읽기 / 항목 추출 / 조항 분류 / 리포트 작성 펼침 콘텐츠 | 정적 목업 (§5, A+B) |
| 완료 요약 칩 값 (페이지 수·표 개수 등) | 정적 목업 |

정적 목업으로 둔 항목 중 일부(페이지 수·표 유무·추출 필드 수·계약 종류·조항 수)는 백엔드 소폭 수정으로 실데이터화가 가능하다(난이도 낮음). 본 작업 범위 밖이며, 후속 결정 사항으로 남긴다.

## 11. 테스트

- 표시 단계 ↔ `JobStage` 매핑 — 9개 `JobStage` 가 6개 표시 단계로 올바로 그룹핑되는지(특히 `classifying`·`retrieving` 분리).
- 스텝 리스트 — 완료 단계가 칩으로 접히고, 진행 단계만 펼쳐지고, 대기 단계가 회색인지.
- `ComparingDetail` — `CellSlice[]` 가 완료/검토 중/대기 3섹션으로 갈리는지. `cells=[]` 일 때 fallback 이 나오는지.
- `ClauseTrace` — 검증 통과 조항과 rewrite loop 을 돈 조항의 4-에이전트 턴이 각각 맞게 렌더되는지. `agent_message.body` 의 raw JSON 이 노출되지 않는지.
- 상태 분기 — `streaming`/`cancel_requested`/`tier1_fake` 가 `StageList` 를 쓰고, 그 외 상태(cancelled/failed/gone/opt-in/재연결)는 기존 화면을 유지하는지.
- `prefers-reduced-motion` — 가드 아래에서 §7 애니메이션이 차단되고 상태 전이는 그대로 반영되는지.

기존 `frontend/src/features/analyze/__tests__/` 중 폐기 컴포넌트에 묶인 테스트는 신규 구조에 맞게 다시 쓴다. 상태 레이어 테스트(`state.ts`·`agentState.ts`·`sseMapper.ts`·`useAnalyze.ts`)는 변경 없으므로 그대로 통과해야 한다.

## 12. 결정 요약

| ID | 결정 |
|---|---|
| D-1 | 컨테이너 = 세로 스텝 리스트. 완료 접힘(요약 칩) / 진행 펼침 / 대기 회색. 가로 컨베이어 폐기 |
| D-2 | 표시 단계 6개. `classifying`·`retrieving` 을 "조항 분류"·"근거 검색"으로 분리 (직전 5단계에서 변경). `stage-labels.ts` 갱신 |
| D-3 | 데이터 부족 4단계(문서 읽기·항목 추출·조항 분류·리포트 작성)는 정적 목업 콘텐츠 + 애니메이션. "장식적 가짜 데이터" 반려를 의도적으로 뒤집은 결정. PII 필드는 마스킹 형태로만 |
| D-4 | comparing = B 패턴(바깥과 동일한 "스텝 + 펼침"). 병렬 3을 완료/검토 중·3/대기 3섹션으로. SVG 토폴로지·마스터-디테일 폐기 |
| D-5 | 애니메이션 = 표현적("더 세게"). 단계 전환은 순차 베이턴 안무. spec-11 "motion 최소"의 의도적 예외이나 `prefers-reduced-motion` 가드는 준수 |
| D-6 | 상태 도트 = 소프트 틴트 채움 + 얇은 SVG 체크. 채도 높은 채움 + 글자 "v" 폐기 |
| D-7 | 백엔드·프론트 상태 레이어 변경 0. UI 컴포넌트만 교체 |

## 13. 참고 목업

브레인스토밍 산출 목업(`docs/superpowers/specs/_mockup-analyze-redesign-*.html`) — 손 CSS 라 실제 스택(Tailwind + spec-11 토큰 + shadcn)으로 번역해 쓰는 *레이아웃·비율·애니메이션 타이밍 참고물*이지 복붙 소스가 아니다. raw hex 는 spec-11 토큰으로 치환한다.

| 파일 | 담긴 것 |
|---|---|
| `_mockup-analyze-redesign-final.html` | 전체 페이지 레이아웃 + "더 세게" 애니메이션 keyframe |
| `_mockup-analyze-redesign-stages.html` | 데이터 부족 4단계 펼침 콘텐츠 + 상태 도트 |
| `_mockup-analyze-redesign-comparing.html` | 대조 분석 3섹션(완료/검토 중·3/대기) |
| `_mockup-analyze-redesign-transition.html` | 단계 전환 순차 베이턴 안무 keyframe |
