# 2026-05-14 — Multi-agent Analyze UI (Comparing Stage Deluxe View)

`comparing` stage 가 active 일 때 사용자에게 노출되는 *multi-agent live 분석 화면* 의 컴포넌트 구조 · 데이터 흐름 · 기존 `StageProgress.tsx` 와의 결합 방식. 본 spec 가 닫는 범위:

- 9-stage rail 의 압축 (9 → 6 stages + "준비 완료" prep chip)
- deluxe panel 구조: topology SVG (단일 좌표계) + cell pager + chat stream + subtrail drilldown + foot
- 각 컴포넌트의 props · state shape · SSE event 소비 mapping
- topology SVG 의 좌표 SOT (`NODES` / `EDGES` const) + viewBox 안 단일 좌표계 룰
- Tier 1 (cache hit) 흐름에서의 deluxe panel skip 동작
- Pretendard 단일 폰트 적용 (이미 `tailwind.config.ts` 에 반영됨)

위임 (본 spec 가 닫지 않는 범위):
- backend orchestration · SSE event 발송 시점 · agent 호출 sequence → `2026-05-14-multiagent-harness-design.md`
- 판례 fixture · `lookup_case_law` → `2026-05-14-case-law-fixture-design.md`
- 분석 종료 후 ReportPage / RiskCard 표시 → spec-13 (UI interactions) 기존 컴포넌트 유지
- 스크롤 reveal 애니메이션 → `2026-05-14-scroll-reveal-design.md` (analyze 페이지에는 *미적용* — 분석 중 화면은 reveal 미적용)

SSOT:
- 시각 = mockup `_mockup-multiagent-integrated-v3.html`
- 좌표계 검증 = mockup `_mockup-multiagent-integrated-v2.html` 의 width stress test 4개 (320 / 480 / 720 / 100%) 의 desync 0 결과

---

## 1. Decision log

| ID | 결정 | 채택 안 |
|---|---|---|
| U-1 | stage rail = 9 → 6 + prep chip | `queued` · `format_conversion` · `validate_post_conversion` 는 prep 단계라 dot rail 에서 제외, prep chip 으로 통합. dot rail = `parsing` · `extracting` · `classifying` · `retrieving` · `comparing` · `assembling` 6개. progress 표시 `7/9 comparing` → `5/6 comparing`. prep chip 상태: **running** 시 = 활성 prep stage 의 i18n 라벨 노출 (queued="대기열" / format_conversion="문서 변환 중" / validate_post_conversion="변환 검증 중"), slate-50/slate-200/slate-500 + spinner. **done** 시 = "준비 완료 · `<prep_duration_ms 초 단위>`", emerald-50/emerald-100/emerald-700 + check disc. label 교체 시 120ms cross-fade |
| U-2 | deluxe panel 구조 | 4 영역 vertical: (a) topology header (단일 SVG, agent 4 node + 3 edge) · (b) cell pager (chip strip 5칸 — 현 cell 수만큼) · (c) chat stream (subtrail + bubble × 4 agent) · (d) foot (4 agent · elapsed · tool calls · upstage 위탁 고지). 기존 `comparing` stage 의 progress bar 를 *치환* |
| U-3 | topology = 단일 SVG 좌표계 | `viewBox="0 0 800 220"`, `preserveAspectRatio` 기본값 (`xMidYMid meet`) 유지 — `"none"` 강제 스트레치 사용 금지. 노드 (halo · disc · icon · label) 와 edge 모두 SVG element 로 한 좌표계 안 배치. HTML `%` + SVG `px` 혼용 금지 (mockup v1 의 desync 사고 재발 방지) |
| U-4 | 좌표 SOT + cell 전환 | TypeScript const `TOPOLOGY = { nodes: {...}, edges: [...] }` 단일 정의. node `(x,y)` 좌표 = `a (140,70)` · `b (140,150)` · `judge (400,110)` · `verifier (660,110)`. edge path 도 같은 상수 참조해 생성. agent state 별 className 분기만으로 시각 토글. **cell 전환 시 동일 `<Topology>` instance 유지 (key remount 안 함), props (`cellId`) 만 변경**. 모든 node 의 className 이 done → pending 으로 역재생되며 **250ms ease-out transition** ("새 cell 시작" 의 시각 cue). cell 내부 forward transition (pending → active → done) = **150ms ease-out** |
| U-5 | chat bubble 구조 | (1) head: avatar + 이름 + role + ts. (2) **subtrail** (`.subtrail` ul, slate-50 박스): 완료 항목 = emerald check + 작업명 + 소요 ms / 진행 중 = spinner + 작업명. **`current/total` N/M progress 표시 없음** (backend `agent_subtask_progress` emit 안 함). (3) body: 최종 message text (Judge 는 navy-900 bubble). **body + check badge 는 `agents[a].message` 존재 시에만 렌더** — `AGENT_DONE` 이 `AGENT_MESSAGE` 보다 먼저 도착해도 빈 body 노출 안 함 (status=done 이지만 message 미도착 시 "결과 정리 중" placeholder + spinner). 기존 retrieve stage 의 `ItemDrilldown` 패턴 이식 |
| U-6 | cell pager | chip strip — done / active / pending 3 상태. cell 수는 retrieve 종료 시 결정된 cell 총개수 (SSE `item_started` 누적 count). 라이브 분석 중 cell 바뀌면 chat reset, topology 의 agent 상태도 reset → 새 cell 분석 시작. **chip strip layout = `overflow-x:auto` (scrollbar thin slate-300)**. `CELL_STARTED` 도착 시 active chip 자동 `scrollIntoView({ inline: "center", behavior: "smooth" })`. chip 클릭 비활성 (status 표시 only). done cell 의 chat 복원은 본 spec out-of-scope (ReportPage 위임) |
| U-7 | Tier 1 skip deluxe | `useTierOneFakeStream` 진입 케이스 (cache hit) 에선 deluxe panel 미진입, 기존 fake stream + 바로 ReportPage. 라이브 토론 = *진짜 분석할 때만* |
| U-8 | font = Pretendard 단일 | mockup v3 결정. `tailwind.config.ts` 이미 `font-sans` 기본 = Pretendard. 모노스페이스 분위기 (eyebrow / stage rail title / 숫자) 는 letter-spacing + uppercase + `tnum` (`font-variant-numeric: tabular-nums`) 로 재현. JetBrains Mono · IBM Plex Mono · Noto Serif KR 본 화면 미사용 |
| U-9 | reveal 애니메이션 — 최초 mount 만 | 본 deluxe panel 안 요소별 IntersectionObserver reveal 미적용 (`useReveal` 미호출). 단 `<ComparingDeluxe>` **최초 mount 시 mount-time CSS animation 1회** 적용 — 250ms ease-out, opacity 0→1 + translateY 8px→0. `comparing` stage 진입 시 패널 등장의 시각 cue. cell 전환은 U-4 (Topology className 토글 250ms) 가 별도 처리. 그 외 시각 효과는 agent halo pulse / edge dash flow / spinner 등 *기능 신호* 만 |

---

## 2. 컴포넌트 트리

```
AnalyzePage
└─ when state.status in (streaming, cancel_requested):
   ├─ <StageProgress />           // 기존 — U-1 압축 적용 (prep chip)
   └─ when state.stage === "comparing":
      └─ <ComparingDeluxe />      // 신규 — U-2 panel (최초 mount 시 250ms fade-up · U-9)
         ├─ if cells.length === 0 && !isCatchUpPending:
         │  └─ <DeluxeReconnectingPlaceholder />  // refresh fallback · §8
         └─ else:
            ├─ <Topology />          // 단일 SVG · U-3/U-4 (cell 전환 250ms / forward 150ms)
            ├─ <CellPager />         // U-6 (horizontal scroll · auto-scrollIntoView)
            ├─ <ChatStream />        // U-5
            │  └─ <AgentBubble />×N  // agent 별 + subtrail (spinner only · body-gate)
            └─ <DeluxeFoot />        // elapsed / tool calls / upstage
```

신규 파일:
- `frontend/src/features/analyze/ComparingDeluxe.tsx` — panel 조립 + reconnect fallback 분기 + 최초 mount fade-up
- `frontend/src/features/analyze/Topology.tsx` — 단일 SVG
- `frontend/src/features/analyze/AgentBubble.tsx` — chat bubble + subtrail + body-gate render
- `frontend/src/features/analyze/CellPager.tsx` — chip strip + auto-scrollIntoView
- `frontend/src/features/analyze/DeluxeReconnectingPlaceholder.tsx` — refresh 후 빈 cells[] 일 때 graceful fallback
- `frontend/src/features/analyze/agentState.ts` — agent state shape + reducer 확장 helpers

기존 파일 수정:
- `frontend/src/features/analyze/StageProgress.tsx` — U-1 prep chip + 9→6 압축
- `frontend/src/features/analyze/state.ts` — agent state 부분 추가 (cell 별 4 agent status + subtask list + 가장 최근 message)
- `frontend/src/features/analyze/sseMapper.ts` — `agent_*` 6 event 매핑 추가
- `frontend/src/features/analyze/AnalyzePage.tsx` — `comparing` stage 시 `<ComparingDeluxe>` 렌더

---

## 3. State shape

`AnalyzeState` 의 `streaming` variant 안 신규 sub-state (cell 단위 agent 진행 추적):

```ts
type AgentId = "a" | "b" | "judge" | "verifier";

interface Subtask {
  id: string;
  label: string;
  status: "running" | "done";
  current?: number;     // progress 가능 시
  total?: number;
  duration_ms?: number;
}

interface AgentSlice {
  status: "pending" | "running" | "done" | "failed";
  started_at?: number;
  ended_at?: number;
  duration_ms?: number;
  subtasks: Subtask[];
  message?: AgentMessageBody;   // agent_message payload
}

interface CellSlice {
  cell_id: string;
  cell_index: number;   // 0-based
  title: string;        // 조항 제목 (예: "주 52시간 초과 — 연장근로 한도 미기재")
  clause_ref: string;   // "§6 · 근로시간"
  status: "pending" | "running" | "done";
  agents: Record<AgentId, AgentSlice>;
}

// 기존 streaming state 확장
interface StreamingState {
  ...
  cells: CellSlice[];
  active_cell_index: number | null;
}
```

reducer action (sseMapper 가 dispatch):
- `AGENT_STARTED { cell_id, agent_id, started_at }`
- `AGENT_SUBTASK_STARTED { cell_id, agent_id, subtask_id, label }`
- `AGENT_SUBTASK_DONE { cell_id, agent_id, subtask_id, duration_ms }`
- `AGENT_MESSAGE { cell_id, agent_id, body, ts }`
- `AGENT_DONE { cell_id, agent_id, duration_ms, status }`
- `CELL_STARTED { cell_id, cell_index, title, clause_ref }` (기존 `item_started` 의 enriched 변형)
- `CELL_DONE { cell_id }` (기존 `item_done`)

`active_cell_index` 는 마지막 `CELL_STARTED` event 의 index 로 갱신.

`Subtask` interface 의 `current` · `total` 필드는 미사용 (`agent_subtask_progress` event 가 emit 안 됨 — U-5 결정). 필드 자체는 호환 위해 nullable 로 보존 가능하나 reducer 에서 set 안 함.

**Race 방어 룰**: `AgentBubble` 의 body 와 check badge 는 `agents[a].message` 존재 시에만 렌더. backend 가 `agent_message → agent_done` 순서를 보장하지만 (harness §4.3), network reorder 또는 React batched dispatch race 발생 시에도 빈 bubble 미노출 (status=done + message 미도착 = "결과 정리 중" placeholder).

---

## 4. Topology component

```tsx
const TOPOLOGY = {
  nodes: {
    a:        { x: 140, y: 70,  icon: "ic-a", label: "Analyzer A", role: "법무 × 표준" },
    b:        { x: 140, y: 150, icon: "ic-b", label: "Analyzer B", role: "실무 × 통계+판례" },
    judge:    { x: 400, y: 110, icon: "ic-j", label: "Judge",      role: "종합 판단" },
    verifier: { x: 660, y: 110, icon: "ic-v", label: "Verifier",   role: "법적 해석 검사" },
  },
  edges: [
    { from: "a",     to: "judge",    pathHint: "curve-down" },
    { from: "b",     to: "judge",    pathHint: "curve-up"   },
    { from: "judge", to: "verifier", pathHint: "straight"   },
  ],
} as const;
```

edge style = state-based: `from` 노드 done + `to` 노드 active → `inflight` (blue dashed + dashoffset animate). 둘 다 done → `done` (emerald solid). 둘 다 pending → `pending` (slate dim).

agent state CSS class on `<g class="node ${state}">`:
- `pending` = slate disc
- `active` = navy disc + halo pulse (2 ring)
- `done` = emerald border + check badge (top-right)
- `judge.done` = navy fill (signature) + check badge

좌표 단일 SOT (`TOPOLOGY.nodes[id].x`, `.y`) 가 SVG path 생성 함수에 그대로 주입 → desync 발생 *컴파일 타임에 불가능*. mockup v2 width stress test (320 / 480 / 720 / 100%) 통과 결과를 본 컴포넌트 acceptance test 로 포팅 (실제 viewport resize 시뮬레이트).

---

## 5. Stage rail 압축 (9 → 6)

기존 `STAGE_ORDER` 9개를 displayed 6개로 줄임:

```ts
const PREP_STAGES = ["queued", "format_conversion", "validate_post_conversion"] as const;
const DISPLAYED_STAGES: JobStage[] = [
  "parsing", "extracting", "classifying", "retrieving", "comparing", "assembling",
];
```

prep chip 표시 룰:
- `state.stage` 가 `DISPLAYED_STAGES` 안에 있으면 prep chip 은 항상 `done` 표시 + 누적 소요 시간 (`prep_duration_ms`)
- `state.stage` 가 `PREP_STAGES` 안에 있는 동안은 prep chip 이 `running` (spinner). dot rail 의 첫 6 dot 은 모두 pending

`StageProgress.tsx` 의 progress 카운터 표기 변경: `7 / 9 · comparing` → `5 / 6 · comparing` (DISPLAYED_STAGES 기준).

기존 e2e 의 `data-testid="stage-row-*"` 식별자는 DISPLAYED_STAGES 6개만 보존. prep stages 의 row 는 *DOM 미렌더*.

**prep chip DOM 식별자 (신규):**
- `data-testid="prep-chip"`
- `data-status="pending|running|done"`
- `data-active-stage="queued|format_conversion|validate_post_conversion"` (running 시만)

`StageProgress.test.tsx:46` 의 "9 stage row 모두 render" 테스트는 다음 2건으로 rewrite:
1. `dot rail = 6 displayed stage, prep stages 는 chip 으로 통합` — `getAllByTestId(/^stage-row-/)` 가 6건, `queryByTestId("stage-row-queued")` 가 null, `getByTestId("prep-chip")` 가 `data-status="done"`
2. `prep stage active 시 prep-chip running + 활성 substage label 노출` — `data-status="running"` + `data-active-stage="format_conversion"` + `textContent` 에 "문서 변환 중" 포함

---

## 6. SSE event mapping (sseMapper.ts 확장)

기존 event 매퍼에 신규 6 event 추가. backend `agent_*` payload → frontend action 1:1:

| SSE event | frontend action |
|---|---|
| `item_started` | `CELL_STARTED { cell_id, cell_index, title, clause_ref }` (기존 enriched) |
| `item_done` | `CELL_DONE { cell_id }` (기존) |
| `agent_started` | `AGENT_STARTED` |
| `agent_subtask_started` | `AGENT_SUBTASK_STARTED` |
| `agent_subtask_done` | `AGENT_SUBTASK_DONE` |
| `agent_message` | `AGENT_MESSAGE` |
| `agent_done` | `AGENT_DONE` |

`agent_subtask_progress` event 는 *현재 backend emit 0건* (U-5 결정 — `MultiAgentBroadcaster.agent_subtask_progress` 메서드는 정의 보존하되 production 호출처 없음). frontend mapping 도 추가 안 함.

Zod schema (`events.zod.ts`) 자동 생성 — backend spec-10 확장 후 `pnpm gen` 1회 (spec-12 D-4 pipeline).

---

## 7. Acceptance criteria

- `comparing` stage active 시 deluxe panel 이 progress bar 자리에 등장. 최초 mount 시 250ms fade-up animation (opacity 0→1 + translateY 8px→0)
- topology SVG 가 컨테이너 폭 320 · 480 · 720 · 1080 4종에서 화살표·노드 desync 0건 (width stress test)
- agent state 변화 (`pending → active → done`) 가 className 토글만으로 시각 반영 (CSS-driven, JS DOM 추가 0). 한 cell 내부 forward transition = 150ms ease-out
- cell 전환 시 `<Topology>` 동일 instance 유지, 모든 node className 이 done → pending 으로 250ms 역재생
- AgentBubble 의 subtrail 이 SSE subtask event 도착에 맞춰 행 추가 + 완료 표시 (spinner + label only, N/M progress 없음)
- AgentBubble body + check badge 는 `agents[a].message` 존재 시만 렌더. **역순 sequence 테스트**: `agent_done` → `agent_message` 순서 입력 시 빈 bubble 미렌더, message 도착 시 정상 표시
- cell pager chip 이 `CELL_STARTED` event 받을 때마다 active 갱신 + auto-scrollIntoView. chip 클릭 비활성
- Tier 1 (cache hit) 케이스에서 deluxe panel 절대 렌더 안 됨 (`useTierOneFakeStream` 흐름 유지)
- prep stages (queued / format_conversion / validate_post_conversion) 가 dot rail 에서 사라짐 + `data-testid="prep-chip"` 통합. running 시 활성 stage label 노출 (cross-fade 120ms)
- 기존 `data-testid="stage-row-comparing"` · `data-testid="stage-cancel-button"` 식별자 보존 (e2e 무영향). 단 `StageProgress.test.tsx:46` 의 9-row 검증 테스트는 6-row + prep-chip 검증 2건으로 rewrite
- refresh 후 `state.cells.length === 0 && !state.isCatchUpPending && stage === "comparing"` 동안 `<DeluxeReconnectingPlaceholder>` (spinner + "다음 cell 시작 대기 중...") 노출, 다음 `CELL_STARTED` event 도착 시 정상 deluxe panel 로 전환
- 모든 텍스트가 Pretendard 사용 — JetBrains Mono / Noto Serif KR / IBM Plex Mono 본 화면 reference 0

---

## 8. Out of scope

- backend agent 호출 sequence · SSE 발송 시점 → multiagent-harness spec
- fixture 데이터 형식 · `lookup_case_law` → case-law-fixture spec
- 판례 trace UI (chip 클릭 시 drawer 등) → Q6 스킵
- 분석 종료 후 ReportPage 의 RiskCard / ComparisonGrid 표시 → spec-13 기존
- 스크롤 reveal 애니메이션 → scroll-reveal spec (분석 화면 미적용 결정 U-9)
- **분석 중 refresh 시 cells[] / agent 진행 상태 복원** — backend cell-level event replay 미지원 (post-hackathon). frontend graceful fallback: `<DeluxeReconnectingPlaceholder>` (spinner + "다음 cell 시작 대기 중...") 만 노출. 다음 `CELL_STARTED` event 도착 시 정상 deluxe 로 전환. cell 1~N-1 의 분석 결과는 backend DB 에 누적되어 ReportPage 에서 노출됨
- done cell 의 chat 복원 / 되감기 — chip 클릭 비활성 (U-6). ReportPage 영역 책임
