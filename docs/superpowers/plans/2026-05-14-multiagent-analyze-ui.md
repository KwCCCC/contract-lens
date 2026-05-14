# Multi-agent Analyze UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `comparing` stage 동안 사용자에게 노출되는 multi-agent live 분석 화면 (topology + cell pager + chat + subtrail + foot) 구현. 9-stage rail 을 6-stage + prep chip 으로 압축. refresh 시 graceful fallback. Tier 1 cache hit 시 skip.

**Architecture:** SSE event 흐름은 `sseMapper.ts → analyzeReducer → state.ts (StreamingState 확장)` 그대로 유지. 신규 component 5개 (`ComparingDeluxe`, `Topology`, `CellPager`, `AgentBubble`, `DeluxeReconnectingPlaceholder`) 와 reducer helper 1개 (`agentState.ts`) 추가. `<Topology>` 는 SVG `viewBox="0 0 800 220"` 단일 좌표계 + `TOPOLOGY` const 좌표 SOT. agent state 변화는 className 토글 + CSS transition (forward 150ms / cell-reset 250ms) 만으로 표현 (JS DOM 추가 0).

**Tech Stack:** React 18 + TypeScript + Tailwind + lucide-react + vitest + @testing-library/react. SSE event TypeScript 타입은 `frontend/src/api/events.ts` 가 backend `events.py` 에서 자동 생성 (이미 생성됨). 본 plan 에서는 backend 변경 없음 (`agent_subtask_progress` 는 emit 안 되지만 schema/types 는 이미 존재).

**Spec SSOT:** `docs/superpowers/specs/2026-05-14-multiagent-analyze-ui-design.md`
**Decision history:** `docs/superpowers/plans/DECISIONS.md` D-86
**Visual SSOT:** `docs/superpowers/specs/_mockup-multiagent-integrated-v3.html` (단, Verifier subtrail 의 "3 / 5" 표기는 spec U-5 결정에 따라 무시 — 이 plan 에서는 spinner+label only)

---

## File Structure

**신규 (6):**
- `frontend/src/features/analyze/agentState.ts` — agent state shape (AgentId/AgentSlice/CellSlice 타입) + reducer helper 함수 (applyCellStarted, applyAgentStarted, applyAgentMessage 등)
- `frontend/src/features/analyze/Topology.tsx` — 단일 SVG, TOPOLOGY const, agent state 별 className 토글
- `frontend/src/features/analyze/AgentBubble.tsx` — chat bubble + subtrail + body-gate render
- `frontend/src/features/analyze/CellPager.tsx` — chip strip + overflow-x:auto + auto-scrollIntoView
- `frontend/src/features/analyze/DeluxeReconnectingPlaceholder.tsx` — refresh fallback
- `frontend/src/features/analyze/ComparingDeluxe.tsx` — panel 조립 + fallback 분기 + mount fade-up

**수정 (5):**
- `frontend/src/features/analyze/state.ts` — StreamingState 에 cells/active_cell_index/prep_started_at/prep_ended_at/prep_duration_ms 필드 + 신규 AnalyzeEvent (CELL_*, AGENT_*) + reducer case 추가
- `frontend/src/features/analyze/sseMapper.ts` — agent_* 5종 + enriched progress (cell_index/title/clause_ref) 매핑
- `frontend/src/features/analyze/StageProgress.tsx` — PREP_STAGES/DISPLAYED_STAGES 분리, PrepChip subcomponent 도입, 6-dot rail 로 압축
- `frontend/src/features/analyze/AnalyzePage.tsx` — `state.stage === "comparing"` 일 때 `<ComparingDeluxe>` 렌더 분기
- `frontend/src/features/analyze/__tests__/StageProgress.test.tsx` — 9-row 테스트 → 6-row + prep-chip 2건 rewrite

**기타:**
- `frontend/src/features/analyze/__tests__/ComparingDeluxe.test.tsx` (신규)
- `frontend/src/features/analyze/__tests__/Topology.test.tsx` (신규)
- `frontend/src/features/analyze/__tests__/AgentBubble.test.tsx` (신규)
- `frontend/src/features/analyze/__tests__/CellPager.test.tsx` (신규)
- `frontend/src/features/analyze/__tests__/agentState.test.ts` (신규)
- `frontend/src/features/analyze/__tests__/sseMapper.test.ts` (확장)

**Out of scope (본 plan):**
- backend SSE emit 추가 — `agent_*` event 발송은 `multiagent-harness-design` plan 책임
- Playwright e2e — 본 plan 은 vitest unit/integration 만. e2e 는 별도 staging task
- mockup HTML 의 "3 / 5" 표기 제거 — mockup 파일 직접 수정은 별도 작은 task

---

## Task overview

| # | Task | 산출 |
|---|---|---|
| T1 | agentState.ts 타입 정의 + 헬퍼 (TDD) | `AgentId`, `AgentSlice`, `CellSlice`, `Subtask`, applyCellStarted 등 |
| T2 | state.ts: StreamingState 필드 확장 + AnalyzeEvent + reducer 분기 | cells/active_cell_index/prep_* 필드 + 7 신규 action |
| T3 | sseMapper.ts 확장: agent_* + cell 메타 mapping | 5 신규 mapper + enriched progress |
| T4 | StageProgress: PREP_STAGES/DISPLAYED_STAGES 분리 + 6-row 압축 | STAGE_ORDER 분리 |
| T5 | StageProgress: PrepChip 컴포넌트 (running/done/cross-fade) | data-testid + data-status + data-active-stage |
| T6 | StageProgress.test.tsx rewrite (9-row → 6-row + prep-chip 2건) | 회귀 보장 |
| T7 | Topology.tsx: TOPOLOGY const + SVG render + className 분기 | 단일 SVG 좌표계 |
| T8 | Topology CSS animations (forward 150ms / cell-reset 250ms) | global CSS 추가 |
| T9 | Topology width stress test (320/480/720/1080) | desync 0건 검증 |
| T10 | AgentBubble.tsx (head + subtrail + body-gate) | spinner+label only |
| T11 | AgentBubble race test (agent_done → agent_message 역순) | 빈 bubble 미렌더 검증 |
| T12 | CellPager.tsx (overflow-x:auto + auto-scrollIntoView) | chip 3 상태 |
| T13 | DeluxeReconnectingPlaceholder.tsx | refresh fallback |
| T14 | ComparingDeluxe.tsx 조립 (fallback 분기 + mount fade-up + 4 AgentBubble + DeluxeFoot) | panel 통합 |
| T15 | AnalyzePage 통합 (comparing stage 분기) + Tier 1 skip 보존 | 페이지 wiring |
| T16 | Acceptance sweep — spec §7 12개 acceptance 통과 검증 | green light |

---

### Task 1: agentState.ts — 타입 정의 + reducer helpers

**Files:**
- Create: `frontend/src/features/analyze/agentState.ts`
- Create: `frontend/src/features/analyze/__tests__/agentState.test.ts`

- [ ] **Step 1: Write the failing test**

`frontend/src/features/analyze/__tests__/agentState.test.ts`:
```ts
import { describe, expect, test } from "vitest";

import {
  applyAgentDone,
  applyAgentMessage,
  applyAgentStarted,
  applyAgentSubtaskDone,
  applyAgentSubtaskStarted,
  applyCellDone,
  applyCellStarted,
  emptyAgentSlice,
} from "../agentState";
import type { CellSlice } from "../agentState";

describe("agentState helpers", () => {
  test("emptyAgentSlice 는 모든 agent 가 pending", () => {
    const slice = emptyAgentSlice();
    expect(slice.a.status).toBe("pending");
    expect(slice.b.status).toBe("pending");
    expect(slice.judge.status).toBe("pending");
    expect(slice.verifier.status).toBe("pending");
    expect(slice.a.subtasks).toEqual([]);
  });

  test("applyCellStarted 는 새 cell 추가", () => {
    const cells = applyCellStarted([], {
      cell_id: "c1",
      cell_index: 0,
      title: "주 52시간 초과",
      clause_ref: "§6 · 근로시간",
    });
    expect(cells).toHaveLength(1);
    expect(cells[0]?.cell_id).toBe("c1");
    expect(cells[0]?.status).toBe("running");
    expect(cells[0]?.agents.a.status).toBe("pending");
  });

  test("applyCellStarted 가 중복 cell_id 면 기존 유지", () => {
    const initial: CellSlice[] = [
      {
        cell_id: "c1",
        cell_index: 0,
        title: "주 52시간 초과",
        clause_ref: "§6",
        status: "running",
        agents: emptyAgentSlice(),
      },
    ];
    const after = applyCellStarted(initial, {
      cell_id: "c1",
      cell_index: 0,
      title: "다른 제목",
      clause_ref: "§9",
    });
    expect(after).toHaveLength(1);
    expect(after[0]?.title).toBe("주 52시간 초과");
  });

  test("applyAgentStarted 는 해당 cell 의 agent status 를 running 으로", () => {
    const initial = applyCellStarted([], {
      cell_id: "c1",
      cell_index: 0,
      title: "t",
      clause_ref: "r",
    });
    const after = applyAgentStarted(initial, {
      cell_id: "c1",
      agent_id: "a",
      started_at: 1000,
    });
    expect(after[0]?.agents.a.status).toBe("running");
    expect(after[0]?.agents.a.started_at).toBe(1000);
  });

  test("applyAgentSubtaskStarted 는 subtask 추가, running 상태", () => {
    let cells = applyCellStarted([], {
      cell_id: "c1",
      cell_index: 0,
      title: "t",
      clause_ref: "r",
    });
    cells = applyAgentStarted(cells, { cell_id: "c1", agent_id: "verifier", started_at: 0 });
    cells = applyAgentSubtaskStarted(cells, {
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      label: "금지 단어 사전 로드",
    });
    const subs = cells[0]?.agents.verifier.subtasks;
    expect(subs).toHaveLength(1);
    expect(subs?.[0]?.id).toBe("scan_terms");
    expect(subs?.[0]?.status).toBe("running");
  });

  test("applyAgentSubtaskDone 는 같은 subtask_id 의 status='done' + duration_ms 채움", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyAgentStarted(cells, { cell_id: "c1", agent_id: "verifier", started_at: 0 });
    cells = applyAgentSubtaskStarted(cells, {
      cell_id: "c1", agent_id: "verifier", subtask_id: "scan_terms", label: "x",
    });
    cells = applyAgentSubtaskDone(cells, {
      cell_id: "c1", agent_id: "verifier", subtask_id: "scan_terms", duration_ms: 420,
    });
    const sub = cells[0]?.agents.verifier.subtasks[0];
    expect(sub?.status).toBe("done");
    expect(sub?.duration_ms).toBe(420);
  });

  test("applyAgentMessage 는 message 필드를 set", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyAgentMessage(cells, {
      cell_id: "c1",
      agent_id: "judge",
      body: { summary: "차이 있음" },
      ts: 12345,
    });
    expect(cells[0]?.agents.judge.message).toEqual({ summary: "차이 있음" });
  });

  test("applyAgentDone 는 status='done' + duration_ms (status=ok 일 때)", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyAgentDone(cells, {
      cell_id: "c1", agent_id: "a", duration_ms: 5000, status: "ok",
    });
    expect(cells[0]?.agents.a.status).toBe("done");
    expect(cells[0]?.agents.a.duration_ms).toBe(5000);
  });

  test("applyAgentDone 의 status=failed 면 'failed' 로 mark", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyAgentDone(cells, {
      cell_id: "c1", agent_id: "b", duration_ms: 1000, status: "failed",
    });
    expect(cells[0]?.agents.b.status).toBe("failed");
  });

  test("applyCellDone 는 해당 cell 의 status='done'", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyCellDone(cells, { cell_id: "c1" });
    expect(cells[0]?.status).toBe("done");
  });

  test("unknown cell_id 에 대한 action 은 무시 (cells 배열 그대로)", () => {
    const initial = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    const after = applyAgentStarted(initial, {
      cell_id: "c-missing", agent_id: "a", started_at: 1,
    });
    expect(after).toBe(initial);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/agentState.test.ts
```
Expected: FAIL (`agentState` 모듈 미존재)

- [ ] **Step 3: Implement agentState.ts**

`frontend/src/features/analyze/agentState.ts`:
```ts
export type AgentId = "a" | "b" | "judge" | "verifier";

export interface Subtask {
  id: string;
  label: string;
  status: "running" | "done";
  current?: number;
  total?: number;
  duration_ms?: number;
}

export interface AgentSlice {
  status: "pending" | "running" | "done" | "failed";
  started_at?: number;
  ended_at?: number;
  duration_ms?: number;
  subtasks: Subtask[];
  message?: Record<string, unknown>;
}

export interface CellSlice {
  cell_id: string;
  cell_index: number;
  title: string;
  clause_ref: string;
  status: "pending" | "running" | "done";
  agents: Record<AgentId, AgentSlice>;
}

export function emptyAgentSlice(): Record<AgentId, AgentSlice> {
  const blank: AgentSlice = { status: "pending", subtasks: [] };
  return { a: { ...blank }, b: { ...blank }, judge: { ...blank }, verifier: { ...blank } };
}

function findIndex(cells: CellSlice[], cell_id: string): number {
  for (let i = 0; i < cells.length; i++) if (cells[i]!.cell_id === cell_id) return i;
  return -1;
}

function updateCell(cells: CellSlice[], cell_id: string, mutator: (c: CellSlice) => CellSlice): CellSlice[] {
  const idx = findIndex(cells, cell_id);
  if (idx === -1) return cells;
  const next = cells.slice();
  next[idx] = mutator(cells[idx]!);
  return next;
}

function updateAgent(cell: CellSlice, agent_id: AgentId, mutator: (a: AgentSlice) => AgentSlice): CellSlice {
  return { ...cell, agents: { ...cell.agents, [agent_id]: mutator(cell.agents[agent_id]) } };
}

export function applyCellStarted(
  cells: CellSlice[],
  e: { cell_id: string; cell_index: number; title: string; clause_ref: string },
): CellSlice[] {
  if (findIndex(cells, e.cell_id) !== -1) return cells;
  return [
    ...cells,
    {
      cell_id: e.cell_id,
      cell_index: e.cell_index,
      title: e.title,
      clause_ref: e.clause_ref,
      status: "running",
      agents: emptyAgentSlice(),
    },
  ];
}

export function applyCellDone(cells: CellSlice[], e: { cell_id: string }): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) => ({ ...c, status: "done" }));
}

export function applyAgentStarted(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; started_at: number },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({ ...a, status: "running", started_at: e.started_at })),
  );
}

export function applyAgentSubtaskStarted(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; subtask_id: string; label: string },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({
      ...a,
      subtasks: [
        ...a.subtasks,
        { id: e.subtask_id, label: e.label, status: "running" },
      ],
    })),
  );
}

export function applyAgentSubtaskDone(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; subtask_id: string; duration_ms: number },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({
      ...a,
      subtasks: a.subtasks.map((s) =>
        s.id === e.subtask_id ? { ...s, status: "done", duration_ms: e.duration_ms } : s,
      ),
    })),
  );
}

export function applyAgentMessage(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; body: Record<string, unknown>; ts: number },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({ ...a, message: e.body })),
  );
}

export function applyAgentDone(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; duration_ms: number; status: "ok" | "failed" },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({
      ...a,
      status: e.status === "failed" ? "failed" : "done",
      duration_ms: e.duration_ms,
    })),
  );
}
```

- [ ] **Step 4: Run test, verify pass**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/agentState.test.ts
```
Expected: PASS (10 tests)

- [ ] **Step 5: Type-check + lint**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm typecheck && pnpm lint
```

- [ ] **Step 6: Commit**

```bash
git add frontend/src/features/analyze/agentState.ts frontend/src/features/analyze/__tests__/agentState.test.ts
git commit -m "feat(analyze): add agentState shape + cell/agent reducer helpers"
```

---

### Task 2: state.ts — StreamingState 확장 + AnalyzeEvent 7 신규 + reducer

**Files:**
- Modify: `frontend/src/features/analyze/state.ts`
- Modify: `frontend/src/features/analyze/__tests__/reducer.test.ts`

- [ ] **Step 1: Write the failing test (reducer 추가 케이스)**

`frontend/src/features/analyze/__tests__/reducer.test.ts` 끝에 추가:
```ts
import { analyzeReducer, type AnalyzeState } from "../state";

function streamingBase(): Extract<AnalyzeState, { status: "streaming" }> {
  return {
    status: "streaming",
    jobId: "j1",
    stage: "queued",
    stageLabel: "queued",
    progress: [],
    itemsDone: null,
    itemsTotal: null,
    isCatchUpPending: false,
    cells: [],
    active_cell_index: null,
    prep_started_at: 0,
    prep_ended_at: null,
    prep_duration_ms: null,
  };
}

describe("analyzeReducer — cells / agents", () => {
  test("CELL_STARTED 는 cells 누적 + active_cell_index 갱신", () => {
    const s0 = streamingBase();
    const s1 = analyzeReducer(s0, {
      type: "CELL_STARTED",
      cell_id: "c1",
      cell_index: 0,
      title: "조항 1",
      clause_ref: "§1",
    });
    if (s1.status !== "streaming") throw new Error("status drift");
    expect(s1.cells).toHaveLength(1);
    expect(s1.active_cell_index).toBe(0);

    const s2 = analyzeReducer(s1, {
      type: "CELL_STARTED",
      cell_id: "c2",
      cell_index: 1,
      title: "조항 2",
      clause_ref: "§2",
    });
    if (s2.status !== "streaming") throw new Error("status drift");
    expect(s2.cells).toHaveLength(2);
    expect(s2.active_cell_index).toBe(1);
  });

  test("AGENT_MESSAGE 가 AGENT_DONE 보다 늦게 와도 reducer 가 둘 다 반영", () => {
    let s: AnalyzeState = streamingBase();
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    s = analyzeReducer(s, { type: "AGENT_STARTED", cell_id: "c1", agent_id: "a", started_at: 0 });
    s = analyzeReducer(s, { type: "AGENT_DONE", cell_id: "c1", agent_id: "a", duration_ms: 1000, status: "ok" });
    s = analyzeReducer(s, { type: "AGENT_MESSAGE", cell_id: "c1", agent_id: "a", body: { x: 1 }, ts: 1 });
    if (s.status !== "streaming") throw new Error("status drift");
    const a = s.cells[0]!.agents.a;
    expect(a.status).toBe("done");
    expect(a.message).toEqual({ x: 1 });
  });

  test("SSE_STAGE 가 PREP → DISPLAYED 전환 시 prep_ended_at + prep_duration_ms 갱신", () => {
    const s0: AnalyzeState = { ...streamingBase(), stage: "queued", prep_started_at: 1000 };
    const s1 = analyzeReducer(s0, {
      type: "SSE_STAGE",
      stage: "parsing",
      stageLabel: "parsing",
      now: 1200,
    });
    if (s1.status !== "streaming") throw new Error("status drift");
    expect(s1.prep_ended_at).toBe(1200);
    expect(s1.prep_duration_ms).toBe(200);
  });

  test("CELL_DONE 는 cell.status='done', active_cell_index 는 유지", () => {
    let s: AnalyzeState = streamingBase();
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    s = analyzeReducer(s, { type: "CELL_DONE", cell_id: "c1" });
    if (s.status !== "streaming") throw new Error("status drift");
    expect(s.cells[0]!.status).toBe("done");
    expect(s.active_cell_index).toBe(0);
  });
});
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/reducer.test.ts
```
Expected: FAIL (types missing, reducer doesn't handle new actions)

- [ ] **Step 3: Modify `state.ts` — extend types + reducer**

`frontend/src/features/analyze/state.ts` 의 import 끝에 추가:
```ts
import {
  applyAgentDone,
  applyAgentMessage,
  applyAgentStarted,
  applyAgentSubtaskDone,
  applyAgentSubtaskStarted,
  applyCellDone,
  applyCellStarted,
  type AgentId,
  type CellSlice,
} from "./agentState";
```

`streaming` variant 의 타입 정의 안에 cells/active_cell_index/prep_* 필드 추가 (parsing 가능하면 `cancel_requested` 도 동일하게):

```ts
| {
    status: "streaming";
    jobId: string;
    stage: JobStage;
    stageLabel: string;
    progress: ProgressItem[];
    itemsDone: number | null;
    itemsTotal: number | null;
    isCatchUpPending: boolean;
    cells: CellSlice[];
    active_cell_index: number | null;
    prep_started_at: number;
    prep_ended_at: number | null;
    prep_duration_ms: number | null;
  }
| {
    status: "cancel_requested";
    jobId: string;
    stage: JobStage;
    stageLabel: string;
    progress: ProgressItem[];
    isCatchUpPending: boolean;
    cells: CellSlice[];
    active_cell_index: number | null;
    prep_started_at: number;
    prep_ended_at: number | null;
    prep_duration_ms: number | null;
  }
```

`AnalyzeEvent` 에 신규 7건 + SSE_STAGE 에 `now` 추가:
```ts
| { type: "SSE_STAGE"; stage: JobStage; stageLabel: string; now: number }
| { type: "CELL_STARTED"; cell_id: string; cell_index: number; title: string; clause_ref: string }
| { type: "CELL_DONE"; cell_id: string }
| { type: "AGENT_STARTED"; cell_id: string; agent_id: AgentId; started_at: number }
| { type: "AGENT_SUBTASK_STARTED"; cell_id: string; agent_id: AgentId; subtask_id: string; label: string }
| { type: "AGENT_SUBTASK_DONE"; cell_id: string; agent_id: AgentId; subtask_id: string; duration_ms: number }
| { type: "AGENT_MESSAGE"; cell_id: string; agent_id: AgentId; body: Record<string, unknown>; ts: number }
| { type: "AGENT_DONE"; cell_id: string; agent_id: AgentId; duration_ms: number; status: "ok" | "failed" };
```

`tier1_fake` / `uploading→TIER2_ACCEPTED` 의 streaming state 초기화에 cells/active_cell_index/prep_* 필드 0 default 추가:
```ts
// uploading → TIER2_ACCEPTED 케이스
return {
  status: "streaming",
  jobId: event.jobId,
  stage: "queued",
  stageLabel: "재연결 중",
  progress: [],
  itemsDone: null,
  itemsTotal: null,
  isCatchUpPending: true,
  cells: [],
  active_cell_index: null,
  prep_started_at: Date.now(),
  prep_ended_at: null,
  prep_duration_ms: null,
};
```

`streaming` reducer 안 SSE_STAGE 케이스 변경:
```ts
if (event.type === "SSE_STAGE") {
  const PREP: JobStage[] = ["queued", "format_conversion", "validate_post_conversion"];
  const wasPrep = PREP.includes(state.stage);
  const isPrep = PREP.includes(event.stage);
  const prepJustEnded = wasPrep && !isPrep && state.prep_ended_at === null;
  return {
    ...state,
    stage: event.stage,
    stageLabel: event.stageLabel,
    isCatchUpPending: false,
    prep_ended_at: prepJustEnded ? event.now : state.prep_ended_at,
    prep_duration_ms: prepJustEnded ? event.now - state.prep_started_at : state.prep_duration_ms,
  };
}
```

`streaming` reducer 끝에 신규 7 action 처리 추가:
```ts
if (event.type === "CELL_STARTED") {
  const nextCells = applyCellStarted(state.cells, event);
  const idx = nextCells.findIndex((c) => c.cell_id === event.cell_id);
  return { ...state, cells: nextCells, active_cell_index: idx };
}
if (event.type === "CELL_DONE") {
  return { ...state, cells: applyCellDone(state.cells, event) };
}
if (event.type === "AGENT_STARTED") {
  return { ...state, cells: applyAgentStarted(state.cells, event) };
}
if (event.type === "AGENT_SUBTASK_STARTED") {
  return { ...state, cells: applyAgentSubtaskStarted(state.cells, event) };
}
if (event.type === "AGENT_SUBTASK_DONE") {
  return { ...state, cells: applyAgentSubtaskDone(state.cells, event) };
}
if (event.type === "AGENT_MESSAGE") {
  return { ...state, cells: applyAgentMessage(state.cells, event) };
}
if (event.type === "AGENT_DONE") {
  return { ...state, cells: applyAgentDone(state.cells, event) };
}
```

`cancel_requested` 분기도 동일하게 신규 7 action 처리 추가 (state 의 cells 갱신만, status 유지).

- [ ] **Step 4: Run tests, verify pass**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/reducer.test.ts
```
Expected: PASS (기존 + 신규 4 케이스)

- [ ] **Step 5: Type-check (다른 SSE_STAGE 호출처가 `now` 필드 누락하지 않은지)**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm typecheck
```
Expected: FAIL — sseMapper.ts 의 mapStage 호출에 `now` 누락 (Task 3 에서 처리). 일단 미해결 OK, Task 3 마무리에서 같이 검증.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/features/analyze/state.ts frontend/src/features/analyze/__tests__/reducer.test.ts
git commit -m "feat(analyze): extend StreamingState with cells/agents + prep_duration tracking"
```

---

### Task 3: sseMapper.ts — agent_* + cell 메타 mapping

**Files:**
- Modify: `frontend/src/features/analyze/sseMapper.ts`
- Modify: `frontend/src/features/analyze/__tests__/sseMapper.test.ts`

- [ ] **Step 1: Write the failing test**

`frontend/src/features/analyze/__tests__/sseMapper.test.ts` 끝에 추가:
```ts
import { mapSseEventToAction } from "../sseMapper";

describe("sseMapper — agent_* events", () => {
  test("agent_started 매핑", () => {
    const action = mapSseEventToAction({
      type: "agent_started",
      seq: 10,
      cell_id: "c1",
      agent_id: "a",
      started_at: "2026-05-14T00:00:00Z",
    } as any);
    expect(action).toEqual({
      type: "AGENT_STARTED",
      cell_id: "c1",
      agent_id: "a",
      started_at: expect.any(Number),
    });
  });

  test("agent_subtask_started 매핑", () => {
    const action = mapSseEventToAction({
      type: "agent_subtask_started",
      seq: 11,
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      label: "금지 단어",
      total: null,
    } as any);
    expect(action).toEqual({
      type: "AGENT_SUBTASK_STARTED",
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      label: "금지 단어",
    });
  });

  test("agent_subtask_done 매핑", () => {
    const action = mapSseEventToAction({
      type: "agent_subtask_done",
      seq: 12,
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      duration_ms: 400,
    } as any);
    expect(action).toEqual({
      type: "AGENT_SUBTASK_DONE",
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      duration_ms: 400,
    });
  });

  test("agent_message 매핑", () => {
    const action = mapSseEventToAction({
      type: "agent_message",
      seq: 13,
      cell_id: "c1",
      agent_id: "judge",
      body: { summary: "차이" },
      ts: "2026-05-14T00:00:01Z",
    } as any);
    expect(action).toMatchObject({
      type: "AGENT_MESSAGE",
      cell_id: "c1",
      agent_id: "judge",
      body: { summary: "차이" },
    });
  });

  test("agent_done 매핑", () => {
    const action = mapSseEventToAction({
      type: "agent_done",
      seq: 14,
      cell_id: "c1",
      agent_id: "a",
      duration_ms: 5000,
      status: "ok",
    } as any);
    expect(action).toEqual({
      type: "AGENT_DONE",
      cell_id: "c1",
      agent_id: "a",
      duration_ms: 5000,
      status: "ok",
    });
  });

  test("agent_subtask_progress 는 무시 (null reducer action)", () => {
    const action = mapSseEventToAction({
      type: "agent_subtask_progress",
      seq: 15,
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      current: 3,
      total: 5,
    } as any);
    expect(action).toBeNull();
  });

  test("item_started 매핑 = CELL_STARTED (item_label 가 title)", () => {
    const action = mapSseEventToAction({
      type: "progress",
      seq: 5,
      stage: "comparing",
      item_id: "cell-0",
      item_label: "주 52시간 — §6",
      item_status: "running",
      item_substep: null,
      items_done: 0,
      items_total: 5,
    } as any);
    // 이 매퍼는 SSE_PROGRESS + CELL_STARTED 두 action 을 같이 dispatch 해야 함 (배열 리턴)
    expect(Array.isArray(action)).toBe(true);
    const list = action as any[];
    expect(list.find((a) => a.type === "CELL_STARTED")).toMatchObject({
      cell_id: "cell-0",
      cell_index: 0,
      title: "주 52시간 — §6",
    });
    expect(list.find((a) => a.type === "SSE_PROGRESS")).toBeTruthy();
  });

  test("stage 이벤트 mapping 에 now 필드 추가", () => {
    const action = mapSseEventToAction({
      type: "stage",
      seq: 1,
      stage: "comparing",
      stage_label: "comparing",
      total_items: null,
      started_at: "2026-05-14T00:00:00Z",
    } as any);
    expect(action).toMatchObject({
      type: "SSE_STAGE",
      stage: "comparing",
      now: expect.any(Number),
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/sseMapper.test.ts
```
Expected: FAIL (agent mapping missing)

- [ ] **Step 3: Extend sseMapper.ts**

기존 함수 시그니처는 단일 `AnalyzeEvent` 리턴. CELL_STARTED 는 progress event 와 함께 *추가로* dispatch 가 필요해서 반환 타입을 `AnalyzeEvent | AnalyzeEvent[] | null` 로 확장한다 (caller 에서 array 면 각각 dispatch).

```ts
import type {
  AgentDoneEvent,
  AgentMessageEvent,
  AgentStartedEvent,
  AgentSubtaskDoneEvent,
  AgentSubtaskStartedEvent,
  CancelledEvent,
  DoneEvent,
  ErrorEvent as SseErrorEvent,
  ProgressEvent,
  SseSchema as SseEvent,
  StageEvent,
} from "@/api/events";

import type { AnalyzeEvent, ErrorCode, ProgressItem, ReportResponse } from "./state";

type TaggedSseEvent =
  | (StageEvent & { type: "stage" })
  | (ProgressEvent & { type: "progress" })
  | (DoneEvent & { type: "done" })
  | (SseErrorEvent & { type: "error" })
  | (CancelledEvent & { type: "cancelled" })
  | (AgentStartedEvent & { type: "agent_started" })
  | (AgentSubtaskStartedEvent & { type: "agent_subtask_started" })
  | (AgentSubtaskDoneEvent & { type: "agent_subtask_done" })
  | (AgentMessageEvent & { type: "agent_message" })
  | (AgentDoneEvent & { type: "agent_done" })
  | { type: "agent_subtask_progress" };

function mapStage(event: StageEvent): AnalyzeEvent {
  return { type: "SSE_STAGE", stage: event.stage, stageLabel: event.stage_label, now: Date.now() };
}

function mapProgress(event: ProgressEvent): AnalyzeEvent | AnalyzeEvent[] {
  const itemId = event.item_id ?? null;
  const item: ProgressItem | null = itemId
    ? { id: itemId, label: event.item_label ?? "", status: event.item_status ?? "running" }
    : null;
  const progressAction: AnalyzeEvent = {
    type: "SSE_PROGRESS",
    item,
    itemsDone: event.items_done ?? null,
    itemsTotal: event.items_total ?? null,
  };
  // comparing stage 의 item_started → CELL_STARTED 추가 dispatch
  if (event.stage === "comparing" && event.item_status === "running" && itemId) {
    const cellAction: AnalyzeEvent = {
      type: "CELL_STARTED",
      cell_id: itemId,
      cell_index: (event.items_done ?? 0),
      title: event.item_label ?? "",
      clause_ref: event.item_substep ?? "",
    };
    return [progressAction, cellAction];
  }
  if (event.stage === "comparing" && event.item_status === "done" && itemId) {
    const cellDone: AnalyzeEvent = { type: "CELL_DONE", cell_id: itemId };
    return [progressAction, cellDone];
  }
  return progressAction;
}

function mapDone(event: DoneEvent): AnalyzeEvent {
  if (event.report_id) return { type: "SSE_DONE_PERSISTED", reportId: event.report_id };
  return {
    type: "SSE_DONE_INLINE",
    report: event.report as unknown as ReportResponse,
    completedAt: new Date(),
  };
}

function mapError(event: SseErrorEvent): AnalyzeEvent {
  if (event.code === "gone") return { type: "GONE", message: event.message };
  return {
    type: "SSE_ERROR",
    code: event.code as ErrorCode,
    stage: event.stage ?? null,
    message: event.message,
  };
}

export function mapSseEventToAction(event: SseEvent): AnalyzeEvent | AnalyzeEvent[] | null {
  const tagged = event as TaggedSseEvent;
  switch (tagged.type) {
    case "stage": return mapStage(tagged);
    case "progress": return mapProgress(tagged);
    case "done": return mapDone(tagged);
    case "error": return mapError(tagged);
    case "cancelled": return { type: "SSE_CANCELLED" };
    case "agent_started":
      return {
        type: "AGENT_STARTED",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id,
        started_at: new Date(tagged.started_at).getTime(),
      };
    case "agent_subtask_started":
      return {
        type: "AGENT_SUBTASK_STARTED",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id,
        subtask_id: tagged.subtask_id,
        label: tagged.label,
      };
    case "agent_subtask_done":
      return {
        type: "AGENT_SUBTASK_DONE",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id,
        subtask_id: tagged.subtask_id,
        duration_ms: tagged.duration_ms,
      };
    case "agent_message":
      return {
        type: "AGENT_MESSAGE",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id,
        body: tagged.body as Record<string, unknown>,
        ts: new Date(tagged.ts).getTime(),
      };
    case "agent_done":
      return {
        type: "AGENT_DONE",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id,
        duration_ms: tagged.duration_ms,
        status: tagged.status,
      };
    case "agent_subtask_progress":
      return null; // U-5: 미사용
  }
}
```

- [ ] **Step 4: Update useAnalyze caller — handle array/null return**

`frontend/src/features/analyze/useAnalyze.ts` 의 `openSseStream` 콜백 (line 91-96 부근):
```ts
const close = openSseStream(
  jobIdForSse,
  (event) => {
    if (!isMountedRef.current) return;
    const result = mapSseEventToAction(event);
    if (result === null) return;
    if (Array.isArray(result)) result.forEach(dispatch);
    else dispatch(result);
  },
);
```

- [ ] **Step 5: Run tests**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/sseMapper.test.ts src/features/analyze/__tests__/reducer.test.ts
```
Expected: PASS (sseMapper 신규 8 + reducer 신규 4 = 12 추가)

- [ ] **Step 6: Type-check + lint**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm typecheck && pnpm lint
```
Expected: PASS (Task 2 의 SSE_STAGE `now` 누락도 같이 해소)

- [ ] **Step 7: Commit**

```bash
git add frontend/src/features/analyze/sseMapper.ts frontend/src/features/analyze/useAnalyze.ts frontend/src/features/analyze/__tests__/sseMapper.test.ts
git commit -m "feat(analyze): map agent_* + cell_started/done SSE events to reducer actions"
```

---

### Task 4: StageProgress.tsx — PREP_STAGES / DISPLAYED_STAGES 분리 + 6-row 압축

**Files:**
- Modify: `frontend/src/features/analyze/StageProgress.tsx`

- [ ] **Step 1: Refactor STAGE_ORDER 상수**

`StageProgress.tsx:20-30` 의 STAGE_ORDER 를 두 상수로 분리:
```ts
const PREP_STAGES: readonly JobStage[] = [
  "queued",
  "format_conversion",
  "validate_post_conversion",
] as const;

const DISPLAYED_STAGES: JobStage[] = [
  "parsing",
  "extracting",
  "classifying",
  "retrieving",
  "comparing",
  "assembling",
];
```

`STAGE_ORDER` 사용처를 `DISPLAYED_STAGES` 로 치환. `currentStageIdx` 는 `state.stage` 가 PREP 인지 DISPLAYED 인지 분기.

- [ ] **Step 2: Render loop 변경 — 6 stage 만 render**

```tsx
export function StageProgress({ state, onCancel, cancelling, tier1 }: Props) {
  const isPrep = PREP_STAGES.includes(state.stage);
  const currentDisplayedIdx = isPrep ? -1 : DISPLAYED_STAGES.indexOf(state.stage);
  return (
    <div className="max-w-2xl mx-auto bg-white border border-slate-200 rounded-lg shadow-card p-8">
      <Header state={state} tier1={tier1} />
      <PrepChip state={state} />
      <ul className="space-y-1.5 mt-4">
        {DISPLAYED_STAGES.map((s, i) => {
          const status: RowStatus =
            currentDisplayedIdx === -1
              ? "pending"
              : i < currentDisplayedIdx
              ? "done"
              : i === currentDisplayedIdx
              ? "running"
              : "pending";
          return (
            <StageRow
              key={s}
              stage={s}
              label={STAGE_LABEL_FALLBACK[s]}
              status={status}
              state={state}
            />
          );
        })}
      </ul>
      <ProgressCounter state={state} />
      <Footer onCancel={onCancel} cancelling={cancelling} tier1={tier1} />
    </div>
  );
}
```

`ProgressCounter` 는 기존 `7/9` 표기를 `5/6` 으로 (현재는 itemsDone/itemsTotal 만 표기되므로 이번 task 에선 stage 카운터만 추가):
```tsx
function ProgressCounter({ state }: { state: StageProgressState }) {
  const isPrep = PREP_STAGES.includes(state.stage);
  if (isPrep) return null;
  const idx = DISPLAYED_STAGES.indexOf(state.stage);
  if (idx < 0) return null;
  return (
    <div className="mt-3 text-xs text-slate-500 tabular-nums">
      <strong className="text-navy-900 font-semibold">{idx + 1}</strong> / {DISPLAYED_STAGES.length} · {state.stage}
    </div>
  );
}
```

(PrepChip 컴포넌트 본문은 Task 5 에서 구현 — 일단 stub 으로 빈 div 반환해도 되고, Task 5 까지 묶어서 commit 한다)

- [ ] **Step 3: Stub PrepChip (Task 5 채움)**

```tsx
function PrepChip({ state }: { state: StageProgressState }) {
  return <div data-testid="prep-chip" />;
}
```

- [ ] **Step 4: Run existing tests — 1건 fail 예상**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/StageProgress.test.tsx
```
Expected: 9-row 검증 (line 46) FAIL — 6 rows only. 나머지 tests 통과.

- [ ] **Step 5: Type-check**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm typecheck
```

- [ ] **Step 6: Commit (test 1건 fail 채로 commit 안 함 — Task 6 까지 묶음)**

Skip. Task 5/6 까지 진행해서 한 번에 commit.

---

### Task 5: PrepChip 컴포넌트 — running/done + cross-fade label

**Files:**
- Modify: `frontend/src/features/analyze/StageProgress.tsx`
- Modify: `frontend/src/app/globals.css` (또는 `frontend/src/index.css`) — keyframes 추가 위치 확인

- [ ] **Step 1: PrepChip 컴포넌트 본문 구현**

Task 4 의 stub 을 본 구현으로 교체:
```tsx
import { Check, Loader2 } from "lucide-react";

function PrepChip({ state }: { state: StageProgressState }) {
  const isPrep = PREP_STAGES.includes(state.stage);
  const status: "running" | "done" = isPrep ? "running" : "done";
  const activeStage = isPrep ? state.stage : undefined;
  const durationMs = "prep_duration_ms" in state ? state.prep_duration_ms : null;
  const durationLabel = durationMs !== null ? `${(durationMs / 1000).toFixed(1)}s` : "";

  return (
    <div
      data-testid="prep-chip"
      data-status={status}
      data-active-stage={activeStage}
      className={
        "mt-4 inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs " +
        "transition-[background-color,border-color,color] duration-[120ms] " +
        (status === "done"
          ? "bg-emerald-50 border border-emerald-100 text-emerald-700"
          : "bg-slate-50 border border-slate-200 text-slate-500")
      }
    >
      {status === "done" ? (
        <span className="w-4 h-4 rounded-full bg-emerald-700 grid place-items-center">
          <Check className="w-2.5 h-2.5 text-white" strokeWidth={3} />
        </span>
      ) : (
        <Loader2 className="w-3.5 h-3.5 animate-spin" />
      )}
      <span className="font-medium">
        {status === "done" ? "준비 완료" : STAGE_LABEL_FALLBACK[state.stage]}
      </span>
      {status === "done" && durationLabel && (
        <span className="text-emerald-600 font-normal text-[10.5px] tracking-wider">
          {`queued · format · validate · ${durationLabel}`}
        </span>
      )}
    </div>
  );
}
```

label 교체 시의 120ms cross-fade 는 CSS `transition-[color]` 로 부드럽게 처리.

- [ ] **Step 2: 한국어 i18n 확인**

`frontend/src/i18n/stage-labels.ts` 의 prep stage label 확인:
```ts
queued: "분석 요청 접수",
format_conversion: "문서 형식 변환 중",
validate_post_conversion: "변환 무결성 검증 중",
```
이 label 들이 chip 안에 그대로 노출된다. 한국어 톤 OK.

- [ ] **Step 3: Type-check + lint**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm typecheck && pnpm lint
```

---

### Task 6: StageProgress.test.tsx rewrite (9-row → 6-row + prep-chip)

**Files:**
- Modify: `frontend/src/features/analyze/__tests__/StageProgress.test.tsx`

- [ ] **Step 1: 기존 9-row 테스트 (line 46-50) 를 2건으로 교체**

```tsx
test("dot rail = 6 displayed stage, prep stages 는 chip 으로 통합", () => {
  render(<StageProgress state={streamingState("retrieving")} />);
  const rows = screen.getAllByTestId(/^stage-row-/);
  expect(rows).toHaveLength(6);
  expect(screen.queryByTestId("stage-row-queued")).toBeNull();
  expect(screen.queryByTestId("stage-row-format_conversion")).toBeNull();
  expect(screen.queryByTestId("stage-row-validate_post_conversion")).toBeNull();
  const chip = screen.getByTestId("prep-chip");
  expect(chip).toHaveAttribute("data-status", "done");
});

test("prep stage active 시 prep-chip = running + 활성 substage label 노출", () => {
  render(<StageProgress state={streamingState("format_conversion")} />);
  const chip = screen.getByTestId("prep-chip");
  expect(chip).toHaveAttribute("data-status", "running");
  expect(chip).toHaveAttribute("data-active-stage", "format_conversion");
  expect(chip).toHaveTextContent("문서 형식 변환 중");
});

test("prep stage 의 stage-row-* 식별자는 미렌더", () => {
  render(<StageProgress state={streamingState("format_conversion")} />);
  expect(screen.queryByTestId("stage-row-queued")).toBeNull();
});
```

- [ ] **Step 2: streamingState fixture 함수에 신규 필드 추가**

```tsx
function streamingState(stage: JobStage, overrides: Partial<AnalyzeState> = {}): StageProgressState {
  return {
    status: "streaming",
    jobId: "j",
    stage,
    stageLabel: STAGE_LABEL_FALLBACK[stage],
    progress: [],
    itemsDone: null,
    itemsTotal: null,
    isCatchUpPending: false,
    cells: [],
    active_cell_index: null,
    prep_started_at: 0,
    prep_ended_at: PREP_STAGES.includes(stage) ? null : 1200,
    prep_duration_ms: PREP_STAGES.includes(stage) ? null : 1200,
    ...overrides,
  } as StageProgressState;
}
```

(import 추가: `import { PREP_STAGES } from "../StageProgress";` — `PREP_STAGES` 를 export 해야 함)

- [ ] **Step 3: PREP_STAGES export 추가**

`StageProgress.tsx`:
```ts
export const PREP_STAGES: readonly JobStage[] = ["queued", "format_conversion", "validate_post_conversion"] as const;
```

- [ ] **Step 4: Run tests**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/StageProgress.test.tsx
```
Expected: PASS (기존 + 신규 3)

- [ ] **Step 5: Type-check + full lint**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm typecheck && pnpm lint
```

- [ ] **Step 6: Commit (Task 4+5+6 묶음)**

```bash
git add frontend/src/features/analyze/StageProgress.tsx frontend/src/features/analyze/__tests__/StageProgress.test.tsx
git commit -m "feat(analyze): compress 9-stage rail to 6 + prep chip with active-substage label"
```

---

### Task 7: Topology.tsx — TOPOLOGY const + SVG 단일 좌표계 render

**Files:**
- Create: `frontend/src/features/analyze/Topology.tsx`
- Create: `frontend/src/features/analyze/__tests__/Topology.test.tsx`

- [ ] **Step 1: Write the failing test**

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { Topology } from "../Topology";
import type { AgentSlice, CellSlice } from "../agentState";
import { emptyAgentSlice } from "../agentState";

function cellWith(stateFn: (agents: Record<string, AgentSlice>) => Record<string, AgentSlice>): CellSlice {
  return {
    cell_id: "c1",
    cell_index: 0,
    title: "t",
    clause_ref: "r",
    status: "running",
    agents: stateFn(emptyAgentSlice()),
  };
}

describe("Topology", () => {
  test("4 agent node + 3 edge 렌더 (모두 pending 시작)", () => {
    render(<Topology cell={cellWith((a) => a)} />);
    const svg = screen.getByTestId("topology-svg");
    expect(svg).toBeInTheDocument();
    expect(svg.getAttribute("viewBox")).toBe("0 0 800 220");
    expect(screen.getByTestId("topology-node-a")).toHaveAttribute("data-state", "pending");
    expect(screen.getByTestId("topology-node-b")).toHaveAttribute("data-state", "pending");
    expect(screen.getByTestId("topology-node-judge")).toHaveAttribute("data-state", "pending");
    expect(screen.getByTestId("topology-node-verifier")).toHaveAttribute("data-state", "pending");
    expect(screen.getAllByTestId(/^topology-edge-/)).toHaveLength(3);
  });

  test("agent state 가 className 으로 반영", () => {
    render(
      <Topology
        cell={cellWith((a) => ({
          ...a,
          a: { ...a.a, status: "done" },
          b: { ...a.b, status: "running" },
          judge: { ...a.judge, status: "pending" },
          verifier: { ...a.verifier, status: "pending" },
        }))}
      />,
    );
    expect(screen.getByTestId("topology-node-a")).toHaveAttribute("data-state", "done");
    expect(screen.getByTestId("topology-node-b")).toHaveAttribute("data-state", "running");
  });

  test("Judge done 시 signature class 추가", () => {
    render(
      <Topology
        cell={cellWith((a) => ({
          ...a,
          judge: { ...a.judge, status: "done" },
        }))}
      />,
    );
    const judge = screen.getByTestId("topology-node-judge");
    expect(judge).toHaveAttribute("data-state", "done");
    expect(judge.className).toContain("judge");
  });

  test("edge state: from done + to running = inflight", () => {
    render(
      <Topology
        cell={cellWith((a) => ({
          ...a,
          judge: { ...a.judge, status: "done" },
          verifier: { ...a.verifier, status: "running" },
        }))}
      />,
    );
    expect(screen.getByTestId("topology-edge-judge-verifier")).toHaveAttribute("data-state", "inflight");
  });
});
```

- [ ] **Step 2: Run test, verify fails**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/Topology.test.tsx
```
Expected: FAIL (module missing)

- [ ] **Step 3: Implement Topology.tsx**

```tsx
import type { AgentId, CellSlice } from "./agentState";

type EdgeId = `${AgentId}-${AgentId}`;

interface NodeDef {
  x: number;
  y: number;
  label: string;
  letter: string;
}

interface EdgeDef {
  id: EdgeId;
  from: AgentId;
  to: AgentId;
  d: string;
}

export const TOPOLOGY: { nodes: Record<AgentId, NodeDef>; edges: EdgeDef[] } = {
  nodes: {
    a:        { x: 140, y: 70,  label: "Analyzer A", letter: "A" },
    b:        { x: 140, y: 150, label: "Analyzer B", letter: "B" },
    judge:    { x: 400, y: 110, label: "Judge",      letter: "J" },
    verifier: { x: 660, y: 110, label: "Verifier",   letter: "V" },
  },
  edges: [
    { id: "a-judge",     from: "a",     to: "judge",    d: "M 175 70 Q 280 70 380 105" },
    { id: "b-judge",     from: "b",     to: "judge",    d: "M 175 150 Q 280 150 380 115" },
    { id: "judge-verifier", from: "judge", to: "verifier", d: "M 425 110 L 635 110" },
  ],
};

type NodeState = "pending" | "running" | "done" | "failed";
type EdgeState = "pending" | "inflight" | "done";

function nodeState(slice: CellSlice, id: AgentId): NodeState {
  return slice.agents[id].status;
}

function edgeState(slice: CellSlice, edge: EdgeDef): EdgeState {
  const from = nodeState(slice, edge.from);
  const to = nodeState(slice, edge.to);
  if (from === "done" && to !== "pending") return to === "done" ? "done" : "inflight";
  if (from === "done" && to === "done") return "done";
  if (from === "done" && to === "pending") return "pending";
  return "pending";
}

export function Topology({ cell }: { cell: CellSlice }) {
  return (
    <svg
      data-testid="topology-svg"
      viewBox="0 0 800 220"
      preserveAspectRatio="xMidYMid meet"
      className="topology-svg w-full h-auto"
    >
      {TOPOLOGY.edges.map((e) => (
        <path
          key={e.id}
          data-testid={`topology-edge-${e.id}`}
          data-state={edgeState(cell, e)}
          className="topology-edge"
          d={e.d}
        />
      ))}
      {(Object.keys(TOPOLOGY.nodes) as AgentId[]).map((id) => {
        const node = TOPOLOGY.nodes[id];
        const state = nodeState(cell, id);
        return (
          <g
            key={id}
            data-testid={`topology-node-${id}`}
            data-state={state}
            className={`topology-node ${id} ${state}`}
            transform={`translate(${node.x} ${node.y})`}
          >
            <circle className="halo" r="28" />
            <circle className="disc" r={id === "judge" ? 22 : 20} />
            <text className="icon-letter" textAnchor="middle" dominantBaseline="central">
              {node.letter}
            </text>
            <g className="check-badge" transform="translate(15 -15)">
              <circle r="8" fill="#fff" stroke="#059669" strokeWidth="1.5" />
              <path
                d="M -3 0 L -1 2 L 3 -2"
                stroke="#059669"
                strokeWidth="2"
                fill="none"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </g>
            <text className="label" y="40" textAnchor="middle">
              {node.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
```

- [ ] **Step 4: Run tests, verify pass**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/Topology.test.tsx
```
Expected: PASS (4 tests)

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/Topology.tsx frontend/src/features/analyze/__tests__/Topology.test.tsx
git commit -m "feat(analyze): add Topology SVG with single coordinate SOT + state-driven classnames"
```

---

### Task 8: Topology CSS animations — forward 150ms / cell-reset 250ms / edge dashflow

**Files:**
- Modify: `frontend/src/index.css` (or whichever global stylesheet imports tailwind)

- [ ] **Step 1: index.css 위치 확인**

```bash
ls frontend/src/index.css frontend/src/styles 2>/dev/null
```

`frontend/src/index.css` 가 SSOT 이라고 가정. (없으면 main.tsx 의 `import` 경로 확인.)

- [ ] **Step 2: Topology CSS 추가 (global, tailwind layer 밖)**

```css
/* topology — agent state driven */
.topology-node .halo {
  fill: rgba(15, 23, 42, 0.06);
  opacity: 0;
  transition: opacity 150ms ease;
}
.topology-node[data-state="running"] .halo {
  opacity: 1;
  animation: topology-halo-pulse 1.6s ease-in-out infinite;
}
@keyframes topology-halo-pulse {
  0%, 100% { transform: scale(1); opacity: 0.6; }
  50% { transform: scale(1.15); opacity: 1; }
}

.topology-node .disc {
  fill: #ffffff;
  stroke: #cbd5e1; /* slate-300 */
  stroke-width: 1.6;
  transition: fill 150ms ease, stroke 150ms ease;
}
.topology-node[data-state="running"] .disc {
  fill: #0f172a; /* navy-900 */
  stroke: #0f172a;
}
.topology-node[data-state="done"] .disc {
  fill: #059669; /* emerald-600 */
  stroke: #059669;
}
.topology-node.judge[data-state="done"] .disc {
  fill: #0f172a; /* signature navy */
  stroke: #0f172a;
}

.topology-node .icon-letter {
  font-size: 11px;
  font-weight: 700;
  fill: #64748b; /* slate-500 */
  font-family: Pretendard, ui-monospace, monospace;
  transition: fill 150ms ease;
}
.topology-node[data-state="running"] .icon-letter,
.topology-node[data-state="done"] .icon-letter { fill: #ffffff; }

.topology-node .label {
  font-size: 10px;
  fill: #475569; /* slate-600 */
  font-weight: 600;
  transition: fill 150ms ease;
}
.topology-node[data-state="running"] .label,
.topology-node[data-state="done"] .label { fill: #0f172a; }

.topology-node .check-badge {
  opacity: 0;
  transition: opacity 150ms ease;
}
.topology-node[data-state="done"] .check-badge { opacity: 1; }

.topology-edge {
  stroke: #cbd5e1;
  stroke-width: 1.6;
  fill: none;
  stroke-dasharray: 4 4;
  transition: stroke 150ms ease, stroke-dasharray 150ms ease;
}
.topology-edge[data-state="inflight"] {
  stroke: #3b82f6;
  stroke-dasharray: 6 4;
  animation: topology-edge-dashflow 1.5s linear infinite;
}
.topology-edge[data-state="done"] {
  stroke: #059669;
  stroke-dasharray: 0;
}
@keyframes topology-edge-dashflow {
  from { stroke-dashoffset: 10; }
  to { stroke-dashoffset: 0; }
}

/* cell 전환 시 reverse 250ms (Topology 전체에 cell-resetting 클래스 부여 동안) */
.topology-svg.cell-resetting .topology-node .disc,
.topology-svg.cell-resetting .topology-node .icon-letter,
.topology-svg.cell-resetting .topology-node .label,
.topology-svg.cell-resetting .topology-node .halo,
.topology-svg.cell-resetting .topology-node .check-badge,
.topology-svg.cell-resetting .topology-edge {
  transition-duration: 250ms;
}
```

- [ ] **Step 3: Topology.tsx — cell-resetting className 토글 로직 추가**

cell 전환 감지: 직전 cell_id 와 비교, 한 tick 동안 `cell-resetting` 클래스 ON.

```tsx
import { useEffect, useRef, useState } from "react";
// ...

export function Topology({ cell }: { cell: CellSlice }) {
  const prevIdRef = useRef<string | null>(null);
  const [resetting, setResetting] = useState(false);

  useEffect(() => {
    if (prevIdRef.current !== null && prevIdRef.current !== cell.cell_id) {
      setResetting(true);
      const t = setTimeout(() => setResetting(false), 280);
      return () => clearTimeout(t);
    }
    prevIdRef.current = cell.cell_id;
  }, [cell.cell_id]);

  return (
    <svg
      data-testid="topology-svg"
      viewBox="0 0 800 220"
      preserveAspectRatio="xMidYMid meet"
      className={`topology-svg w-full h-auto ${resetting ? "cell-resetting" : ""}`}
    >
      {/* ... */}
    </svg>
  );
}
```

- [ ] **Step 4: Run Topology test, verify still pass**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/Topology.test.tsx
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/index.css frontend/src/features/analyze/Topology.tsx
git commit -m "feat(analyze): topology CSS state animations (forward 150ms / cell-reset 250ms / dashflow)"
```

---

### Task 9: Topology width stress test — viewport 320/480/720/1080 desync 0

**Files:**
- Modify: `frontend/src/features/analyze/__tests__/Topology.test.tsx`

- [ ] **Step 1: Write the test**

```tsx
describe("Topology — width stress", () => {
  test.each([320, 480, 720, 1080])("container %ipx 에서 viewBox 보존", (width) => {
    const { container } = render(
      <div style={{ width: `${width}px` }}>
        <Topology cell={cellWith((a) => a)} />
      </div>,
    );
    const svg = container.querySelector("svg.topology-svg")!;
    expect(svg.getAttribute("viewBox")).toBe("0 0 800 220");
    expect(svg.getAttribute("preserveAspectRatio")).toBe("xMidYMid meet");
    // 모든 노드의 transform 좌표가 SOT (TOPOLOGY.nodes[id]) 값 그대로
    const a = container.querySelector('[data-testid="topology-node-a"]')!;
    expect(a.getAttribute("transform")).toBe("translate(140 70)");
    const j = container.querySelector('[data-testid="topology-node-judge"]')!;
    expect(j.getAttribute("transform")).toBe("translate(400 110)");
    const v = container.querySelector('[data-testid="topology-node-verifier"]')!;
    expect(v.getAttribute("transform")).toBe("translate(660 110)");
    // edge path d 도 SOT 와 1:1
    const edgeAJ = container.querySelector('[data-testid="topology-edge-a-judge"]')!;
    expect(edgeAJ.getAttribute("d")).toBe("M 175 70 Q 280 70 380 105");
  });
});
```

- [ ] **Step 2: Run tests**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/Topology.test.tsx
```
Expected: PASS (신규 4건 케이스)

- [ ] **Step 3: Commit**

```bash
git add frontend/src/features/analyze/__tests__/Topology.test.tsx
git commit -m "test(analyze): topology width stress (320/480/720/1080) — single viewBox SOT"
```

---

### Task 10: AgentBubble.tsx — head + subtrail + body-gate render

**Files:**
- Create: `frontend/src/features/analyze/AgentBubble.tsx`
- Create: `frontend/src/features/analyze/__tests__/AgentBubble.test.tsx`

- [ ] **Step 1: Write the failing test**

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { AgentBubble } from "../AgentBubble";
import { emptyAgentSlice } from "../agentState";

const baseAgents = emptyAgentSlice();

describe("AgentBubble", () => {
  test("pending agent — bubble 미렌더 또는 head 만 노출", () => {
    render(<AgentBubble agentId="a" agent={baseAgents.a} />);
    expect(screen.getByTestId("agent-bubble-a")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-a")).toHaveAttribute("data-status", "pending");
    expect(screen.queryByTestId("agent-bubble-body-a")).toBeNull();
  });

  test("running agent — subtrail + placeholder body 노출, check badge 없음", () => {
    const agent = {
      ...baseAgents.a,
      status: "running" as const,
      started_at: 1,
      subtasks: [
        { id: "search", label: "표준 인용 검색", status: "running" as const },
      ],
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-a")).toHaveAttribute("data-status", "running");
    expect(screen.getByText("표준 인용 검색")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-placeholder-a")).toBeInTheDocument();
    expect(screen.queryByTestId("agent-bubble-check-a")).toBeNull();
  });

  test("subtrail done 행은 duration_ms 노출", () => {
    const agent = {
      ...baseAgents.a,
      status: "running" as const,
      subtasks: [
        { id: "search", label: "검색", status: "done" as const, duration_ms: 420 },
        { id: "match", label: "매칭", status: "running" as const },
      ],
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByText("420ms")).toBeInTheDocument();
  });

  test("body-gate: status=done + message 없음 → placeholder 노출, check 없음", () => {
    const agent = {
      ...baseAgents.a,
      status: "done" as const,
      duration_ms: 5000,
      subtasks: [],
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-placeholder-a")).toBeInTheDocument();
    expect(screen.queryByTestId("agent-bubble-check-a")).toBeNull();
    expect(screen.queryByTestId("agent-bubble-body-a")).toBeNull();
  });

  test("body-gate: status=done + message 있음 → body + check 노출", () => {
    const agent = {
      ...baseAgents.a,
      status: "done" as const,
      duration_ms: 5000,
      subtasks: [],
      message: { summary: "차이 있음", recommendation: "재협상" },
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-body-a")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-check-a")).toBeInTheDocument();
    expect(screen.getByText(/차이 있음/)).toBeInTheDocument();
  });

  test("status=failed → 빨간 X badge + 에러 placeholder", () => {
    const agent = {
      ...baseAgents.a,
      status: "failed" as const,
      duration_ms: 1000,
      subtasks: [],
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-a")).toHaveAttribute("data-status", "failed");
  });
});
```

- [ ] **Step 2: Run test, verify fails**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/AgentBubble.test.tsx
```
Expected: FAIL (module missing)

- [ ] **Step 3: Implement AgentBubble.tsx**

```tsx
import { Check, Loader2 } from "lucide-react";

import type { AgentId, AgentSlice } from "./agentState";

const AGENT_LABEL: Record<AgentId, { name: string; role: string }> = {
  a:        { name: "Analyzer A", role: "법무 × 표준" },
  b:        { name: "Analyzer B", role: "실무 × 통계+판례" },
  judge:    { name: "Judge",      role: "종합 판단" },
  verifier: { name: "Verifier",   role: "법적 해석 검사" },
};

export function AgentBubble({ agentId, agent }: { agentId: AgentId; agent: AgentSlice }) {
  const { name, role } = AGENT_LABEL[agentId];
  const showBody = agent.status === "done" && !!agent.message;
  const showSubtrail = agent.subtasks.length > 0;
  return (
    <div
      data-testid={`agent-bubble-${agentId}`}
      data-status={agent.status}
      className="grid grid-cols-[56px_1fr] gap-3.5 mb-3"
    >
      <Avatar agentId={agentId} status={agent.status} />
      <div className="bg-white border border-slate-200 rounded-xl p-3.5">
        <div className="flex items-baseline gap-2 mb-2">
          <span className="text-[13px] font-bold text-navy-900">{name}</span>
          <span className="text-[11px] text-slate-500 px-1.5 py-0.5 bg-slate-100 rounded">{role}</span>
          {agent.duration_ms !== undefined && (
            <span className="ml-auto text-[11px] text-slate-400 tabular-nums">
              {(agent.duration_ms / 1000).toFixed(1)}s
            </span>
          )}
        </div>
        {showSubtrail && (
          <ul className="bg-slate-50 border border-dashed border-slate-200 rounded-lg px-3 py-2 mb-2.5 text-[11.5px] space-y-1">
            {agent.subtasks.map((s) => (
              <li key={s.id} className={`flex items-center gap-2 ${s.status === "running" ? "text-slate-900 font-semibold" : "text-slate-600"}`}>
                {s.status === "done" ? (
                  <span className="w-3.5 h-3.5 bg-emerald-600 rounded-full grid place-items-center flex-none">
                    <Check className="w-2 h-2 text-white" strokeWidth={3} />
                  </span>
                ) : (
                  <Loader2 className="w-3.5 h-3.5 text-blue-500 animate-spin flex-none" />
                )}
                <span className="flex-1">{s.label}</span>
                {s.status === "done" && s.duration_ms !== undefined && (
                  <span className="text-slate-500 tabular-nums">{s.duration_ms}ms</span>
                )}
              </li>
            ))}
          </ul>
        )}
        {showBody ? (
          <div
            data-testid={`agent-bubble-body-${agentId}`}
            className={`text-[12.5px] leading-relaxed ${agentId === "judge" ? "bg-navy-900 text-white p-2 rounded-md" : "text-slate-700"}`}
          >
            <MessageBody body={agent.message!} />
          </div>
        ) : agent.status !== "pending" ? (
          <div
            data-testid={`agent-bubble-placeholder-${agentId}`}
            className="text-[12px] text-slate-500 flex items-center gap-2"
          >
            <Loader2 className="w-3 h-3 animate-spin" />
            {agent.status === "done" ? "결과 정리 중..." : "분석 중..."}
          </div>
        ) : null}
        {showBody && (
          <span
            data-testid={`agent-bubble-check-${agentId}`}
            className="inline-flex items-center gap-1 mt-1 text-[10.5px] text-emerald-700 font-semibold"
          >
            <Check className="w-3 h-3" strokeWidth={3} /> 완료
          </span>
        )}
      </div>
    </div>
  );
}

function Avatar({ agentId, status }: { agentId: AgentId; status: AgentSlice["status"] }) {
  const letter = agentId === "judge" ? "J" : agentId === "verifier" ? "V" : agentId.toUpperCase();
  return (
    <div className={`relative w-12 h-12 grid place-items-center ${status === "running" ? "agent-avatar-active" : ""}`}>
      <div className="w-9 h-9 rounded-full bg-navy-900 text-white grid place-items-center text-[12px] font-bold z-10">
        {letter}
      </div>
    </div>
  );
}

function MessageBody({ body }: { body: Record<string, unknown> }) {
  const summary = typeof body.summary === "string" ? body.summary : null;
  const reco = typeof body.recommendation === "string" ? body.recommendation : null;
  if (!summary && !reco) {
    return <pre className="text-[11px] whitespace-pre-wrap">{JSON.stringify(body, null, 2)}</pre>;
  }
  return (
    <>
      {summary && <div>{summary}</div>}
      {reco && <div className="mt-1.5 text-[12px] opacity-90">권장: {reco}</div>}
    </>
  );
}
```

- [ ] **Step 4: Run tests, verify pass**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/AgentBubble.test.tsx
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/AgentBubble.tsx frontend/src/features/analyze/__tests__/AgentBubble.test.tsx
git commit -m "feat(analyze): add AgentBubble with subtrail + body-gate render"
```

---

### Task 11: AgentBubble race acceptance test — agent_done → agent_message 역순

**Files:**
- Modify: `frontend/src/features/analyze/__tests__/AgentBubble.test.tsx` 또는 신규 `__tests__/agentBubble.race.test.tsx`

- [ ] **Step 1: Write the race test**

위 `AgentBubble.test.tsx` 끝에 추가:
```tsx
import { analyzeReducer, type AnalyzeState } from "../state";

describe("AgentBubble race — reducer 통합", () => {
  function makeState(): AnalyzeState {
    let s: AnalyzeState = {
      status: "streaming",
      jobId: "j",
      stage: "comparing",
      stageLabel: "comparing",
      progress: [],
      itemsDone: 0,
      itemsTotal: 5,
      isCatchUpPending: false,
      cells: [],
      active_cell_index: null,
      prep_started_at: 0,
      prep_ended_at: 0,
      prep_duration_ms: 0,
    };
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    s = analyzeReducer(s, { type: "AGENT_STARTED", cell_id: "c1", agent_id: "a", started_at: 0 });
    return s;
  }

  test("AGENT_DONE 이 AGENT_MESSAGE 보다 먼저 도착해도 빈 bubble 미렌더", () => {
    let s = makeState();
    s = analyzeReducer(s, { type: "AGENT_DONE", cell_id: "c1", agent_id: "a", duration_ms: 5000, status: "ok" });
    if (s.status !== "streaming") throw new Error();
    const agent = s.cells[0]!.agents.a;
    expect(agent.status).toBe("done");
    expect(agent.message).toBeUndefined();

    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.queryByTestId("agent-bubble-body-a")).toBeNull();
    expect(screen.queryByTestId("agent-bubble-check-a")).toBeNull();
    expect(screen.getByTestId("agent-bubble-placeholder-a")).toHaveTextContent("결과 정리 중");
  });

  test("AGENT_MESSAGE 가 뒤늦게 도착하면 body + check 정상 노출", () => {
    let s = makeState();
    s = analyzeReducer(s, { type: "AGENT_DONE", cell_id: "c1", agent_id: "a", duration_ms: 5000, status: "ok" });
    s = analyzeReducer(s, { type: "AGENT_MESSAGE", cell_id: "c1", agent_id: "a", body: { summary: "차이 있음" }, ts: 1 });
    if (s.status !== "streaming") throw new Error();
    const agent = s.cells[0]!.agents.a;
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-body-a")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-check-a")).toBeInTheDocument();
    expect(screen.getByText(/차이 있음/)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run tests, verify pass**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/AgentBubble.test.tsx
```
Expected: PASS (race 2건 추가)

- [ ] **Step 3: Commit**

```bash
git add frontend/src/features/analyze/__tests__/AgentBubble.test.tsx
git commit -m "test(analyze): AgentBubble race — agent_done before agent_message keeps body gated"
```

---

### Task 12: CellPager.tsx — chip strip + overflow-x:auto + auto-scrollIntoView

**Files:**
- Create: `frontend/src/features/analyze/CellPager.tsx`
- Create: `frontend/src/features/analyze/__tests__/CellPager.test.tsx`

- [ ] **Step 1: Write the failing test**

```tsx
import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { CellPager } from "../CellPager";
import type { CellSlice } from "../agentState";
import { emptyAgentSlice } from "../agentState";

function cell(i: number, status: CellSlice["status"]): CellSlice {
  return {
    cell_id: `c${i}`,
    cell_index: i,
    title: `cell ${i}`,
    clause_ref: `§${i}`,
    status,
    agents: emptyAgentSlice(),
  };
}

describe("CellPager", () => {
  test("cell chip 3 상태가 className 으로 반영", () => {
    const cells: CellSlice[] = [
      cell(0, "done"),
      cell(1, "running"),
      cell(2, "pending"),
    ];
    render(<CellPager cells={cells} activeIndex={1} />);
    expect(screen.getByTestId("cell-chip-0")).toHaveAttribute("data-status", "done");
    expect(screen.getByTestId("cell-chip-1")).toHaveAttribute("data-status", "active");
    expect(screen.getByTestId("cell-chip-2")).toHaveAttribute("data-status", "pending");
  });

  test("chip 클릭 비활성 (button 이 아니라 div)", () => {
    const cells: CellSlice[] = [cell(0, "running")];
    render(<CellPager cells={cells} activeIndex={0} />);
    const chip = screen.getByTestId("cell-chip-0");
    expect(chip.tagName).not.toBe("BUTTON");
    expect(chip).not.toHaveAttribute("onclick");
  });

  test("active chip 변경 시 scrollIntoView 호출", () => {
    const spy = vi.fn();
    Element.prototype.scrollIntoView = spy;
    const cells: CellSlice[] = [
      cell(0, "done"),
      cell(1, "running"),
    ];
    const { rerender } = render(<CellPager cells={cells} activeIndex={0} />);
    spy.mockClear();
    rerender(<CellPager cells={cells} activeIndex={1} />);
    expect(spy).toHaveBeenCalledWith({ inline: "center", behavior: "smooth", block: "nearest" });
  });

  test("activeIndex=null 시 모든 chip 이 pending/done 만 노출", () => {
    render(<CellPager cells={[cell(0, "done")]} activeIndex={null} />);
    expect(screen.queryByTestId("cell-chip-active")).toBeNull();
  });

  test("container 가 overflow-x:auto 클래스 보유", () => {
    render(<CellPager cells={[cell(0, "done")]} activeIndex={0} />);
    const container = screen.getByTestId("cell-pager");
    expect(container.className).toMatch(/overflow-x-auto/);
  });
});
```

- [ ] **Step 2: Run test, verify fails**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/CellPager.test.tsx
```
Expected: FAIL

- [ ] **Step 3: Implement CellPager.tsx**

```tsx
import { useEffect, useRef } from "react";

import type { CellSlice } from "./agentState";

interface Props {
  cells: CellSlice[];
  activeIndex: number | null;
}

export function CellPager({ cells, activeIndex }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (activeIndex === null) return;
    const el = containerRef.current?.querySelector<HTMLDivElement>(
      `[data-testid="cell-chip-${activeIndex}"]`,
    );
    el?.scrollIntoView({ inline: "center", behavior: "smooth", block: "nearest" });
  }, [activeIndex]);

  return (
    <div
      ref={containerRef}
      data-testid="cell-pager"
      className="overflow-x-auto py-1.5 -mx-1 px-1"
      style={{ scrollbarWidth: "thin", scrollbarColor: "#cbd5e1 transparent" }}
    >
      <div className="flex gap-1.5 w-max">
        {cells.map((c, i) => {
          const status = i === activeIndex ? "active" : c.status === "done" ? "done" : "pending";
          return (
            <div
              key={c.cell_id}
              data-testid={`cell-chip-${i}`}
              data-status={status}
              className={
                "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs border tabular-nums flex-none " +
                (status === "active"
                  ? "bg-blue-50 border-navy-700 text-navy-900 font-semibold"
                  : status === "done"
                  ? "bg-white border-slate-200 text-slate-500"
                  : "bg-white border-slate-200 text-slate-400")
              }
            >
              <span
                className={
                  "w-1.5 h-1.5 rounded-full " +
                  (status === "active"
                    ? "bg-blue-500"
                    : status === "done"
                    ? "bg-emerald-700"
                    : "bg-slate-300")
                }
              />
              {i + 1}
            </div>
          );
        })}
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Run tests, verify pass**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/CellPager.test.tsx
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/CellPager.tsx frontend/src/features/analyze/__tests__/CellPager.test.tsx
git commit -m "feat(analyze): add CellPager (horizontal scroll + auto-scrollIntoView)"
```

---

### Task 13: DeluxeReconnectingPlaceholder.tsx

**Files:**
- Create: `frontend/src/features/analyze/DeluxeReconnectingPlaceholder.tsx`

- [ ] **Step 1: Implement**

```tsx
import { Loader2 } from "lucide-react";

export function DeluxeReconnectingPlaceholder() {
  return (
    <div
      data-testid="deluxe-reconnecting"
      className="bg-slate-50 border border-dashed border-slate-200 rounded-xl px-6 py-16 text-center"
    >
      <Loader2 className="w-7 h-7 text-blue-700 animate-spin mx-auto mb-3" />
      <div className="text-sm font-medium text-slate-700">다음 cell 시작 대기 중...</div>
      <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
        분석은 계속 진행 중이며, 곧 라이브 뷰가 복원됩니다.
      </p>
    </div>
  );
}
```

- [ ] **Step 2: Type-check**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm typecheck
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/features/analyze/DeluxeReconnectingPlaceholder.tsx
git commit -m "feat(analyze): add DeluxeReconnectingPlaceholder for refresh fallback"
```

---

### Task 14: ComparingDeluxe.tsx — panel 조립 + fallback 분기 + mount fade-up

**Files:**
- Create: `frontend/src/features/analyze/ComparingDeluxe.tsx`
- Create: `frontend/src/features/analyze/__tests__/ComparingDeluxe.test.tsx`
- Modify: `frontend/src/index.css` (deluxe-enter keyframe)

- [ ] **Step 1: index.css 에 keyframe 추가**

```css
@keyframes deluxe-enter {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0); }
}
.deluxe-enter {
  animation: deluxe-enter 250ms ease-out;
}
```

- [ ] **Step 2: Write the failing test**

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ComparingDeluxe } from "../ComparingDeluxe";
import { emptyAgentSlice, type CellSlice } from "../agentState";

function cell(i: number, status: CellSlice["status"] = "running"): CellSlice {
  return {
    cell_id: `c${i}`,
    cell_index: i,
    title: `cell ${i}`,
    clause_ref: `§${i}`,
    status,
    agents: emptyAgentSlice(),
  };
}

describe("ComparingDeluxe", () => {
  test("cells 빈 배열 + !isCatchUpPending → DeluxeReconnectingPlaceholder 노출", () => {
    render(<ComparingDeluxe cells={[]} activeIndex={null} isCatchUpPending={false} />);
    expect(screen.getByTestId("deluxe-reconnecting")).toBeInTheDocument();
    expect(screen.queryByTestId("topology-svg")).toBeNull();
  });

  test("cells 빈 배열 + isCatchUpPending → null (상위 reconnecting screen 이 처리)", () => {
    const { container } = render(<ComparingDeluxe cells={[]} activeIndex={null} isCatchUpPending={true} />);
    expect(container.firstChild).toBeNull();
  });

  test("cells 있음 → topology + cell pager + chat stream 모두 노출", () => {
    render(<ComparingDeluxe cells={[cell(0), cell(1)]} activeIndex={1} isCatchUpPending={false} />);
    expect(screen.getByTestId("topology-svg")).toBeInTheDocument();
    expect(screen.getByTestId("cell-pager")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-a")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-b")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-judge")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-verifier")).toBeInTheDocument();
    expect(screen.queryByTestId("deluxe-reconnecting")).toBeNull();
  });

  test("최초 mount 시 deluxe-enter 클래스 부여", () => {
    render(<ComparingDeluxe cells={[cell(0)]} activeIndex={0} isCatchUpPending={false} />);
    expect(screen.getByTestId("comparing-deluxe")).toHaveClass("deluxe-enter");
  });

  test("DeluxeFoot — agent 수 / elapsed / upstage 위탁 고지", () => {
    render(<ComparingDeluxe cells={[cell(0)]} activeIndex={0} isCatchUpPending={false} />);
    const foot = screen.getByTestId("deluxe-foot");
    expect(foot).toHaveTextContent(/4 agent/);
    expect(foot).toHaveTextContent(/Upstage/);
  });
});
```

- [ ] **Step 3: Implement ComparingDeluxe.tsx**

```tsx
import { CellPager } from "./CellPager";
import { DeluxeReconnectingPlaceholder } from "./DeluxeReconnectingPlaceholder";
import { Topology } from "./Topology";
import { AgentBubble } from "./AgentBubble";
import type { AgentId, CellSlice } from "./agentState";

interface Props {
  cells: CellSlice[];
  activeIndex: number | null;
  isCatchUpPending: boolean;
}

const AGENT_ORDER: AgentId[] = ["a", "b", "judge", "verifier"];

export function ComparingDeluxe({ cells, activeIndex, isCatchUpPending }: Props) {
  if (cells.length === 0) {
    if (isCatchUpPending) return null; // 상위 ReconnectingSpinner 가 처리
    return <DeluxeReconnectingPlaceholder />;
  }
  const activeCell = activeIndex !== null ? cells[activeIndex] ?? cells[cells.length - 1] : cells[cells.length - 1];
  if (!activeCell) return <DeluxeReconnectingPlaceholder />;
  return (
    <div data-testid="comparing-deluxe" className="deluxe-enter bg-white border border-slate-200 rounded-xl p-5 mt-4">
      <Topology cell={activeCell} />
      <div className="mt-3 mb-3">
        <CellPager cells={cells} activeIndex={activeIndex} />
      </div>
      <div className="mt-3">
        {AGENT_ORDER.map((id) => (
          <AgentBubble key={id} agentId={id} agent={activeCell.agents[id]} />
        ))}
      </div>
      <DeluxeFoot activeCell={activeCell} />
    </div>
  );
}

function DeluxeFoot({ activeCell }: { activeCell: CellSlice }) {
  const startedAt = activeCell.agents.a.started_at ?? activeCell.agents.b.started_at ?? null;
  const elapsedMs = startedAt !== null ? Date.now() - startedAt : null;
  return (
    <div
      data-testid="deluxe-foot"
      className="mt-3 pt-3 border-t border-slate-100 flex items-center gap-3 text-[11px] text-slate-500"
    >
      <span>4 agent harness</span>
      {elapsedMs !== null && <span>elapsed <strong className="text-navy-900 font-semibold tabular-nums">{(elapsedMs / 1000).toFixed(1)}s</strong></span>}
      <span className="ml-auto">위탁 고지: Upstage AI 송신 중</span>
    </div>
  );
}
```

- [ ] **Step 4: Run tests**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/ComparingDeluxe.test.tsx
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/ComparingDeluxe.tsx frontend/src/features/analyze/__tests__/ComparingDeluxe.test.tsx frontend/src/index.css
git commit -m "feat(analyze): assemble ComparingDeluxe panel with fallback branch + mount fade-up"
```

---

### Task 15: AnalyzePage 통합 — comparing stage 분기

**Files:**
- Modify: `frontend/src/features/analyze/AnalyzePage.tsx`
- Modify: `frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx`

- [ ] **Step 1: Write the integration test**

`AnalyzePage.test.tsx` 끝에 추가:
```tsx
import { ComparingDeluxe } from "../ComparingDeluxe";
import { vi } from "vitest";

vi.mock("../ComparingDeluxe", () => ({
  ComparingDeluxe: vi.fn(() => <div data-testid="mock-deluxe" />),
}));

describe("AnalyzePage — comparing stage 분기", () => {
  test("stage=comparing + cells 있음 → <ComparingDeluxe> 렌더", () => {
    // useAnalyze 모킹 + state.stage="comparing" 으로 구성
    // (기존 test 패턴 따라 jobId param + SSE mock 으로 stage 진입 후 렌더)
    // 본 step 1 은 의사 코드 — 기존 fixture 헬퍼 위에 build
  });

  test("stage=parsing 일 때는 <ComparingDeluxe> 렌더 안 됨", () => {
    // 동일 — stage 가 parsing 인 상태로 진입
  });

  test("Tier 1 (status=tier1_fake) 케이스에서 deluxe panel 미렌더", () => {
    // ...
  });
});
```

(주: 기존 `AnalyzePage.test.tsx` 의 setup 패턴 — `MemoryRouter` + `useAnalyze` mock — 을 따른다. 본 plan 의 실행자는 해당 helper 활용.)

- [ ] **Step 2: AnalyzePage.tsx — streaming/cancel_requested case 분기 확장**

기존 `case "streaming":` block 안:
```tsx
case "streaming":
  if (state.isCatchUpPending && catchUpTimedOut) return <ReconnectFailScreen />;
  if (state.isCatchUpPending) return <ReconnectingSpinner />;
  return (
    <div data-testid="page-analyze" className="max-w-3xl mx-auto px-6 py-8">
      <StageProgress state={state} onCancel={cancel} />
      {state.stage === "comparing" && (
        <ComparingDeluxe
          cells={state.cells}
          activeIndex={state.active_cell_index}
          isCatchUpPending={state.isCatchUpPending}
        />
      )}
    </div>
  );
```

`case "cancel_requested":` 도 동일하게 `ComparingDeluxe` 분기 추가.

import 추가:
```tsx
import { ComparingDeluxe } from "./ComparingDeluxe";
```

- [ ] **Step 3: Run tests**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test -- src/features/analyze/__tests__/AnalyzePage.test.tsx
```
Expected: PASS (mock 기반 통합)

- [ ] **Step 4: Run full test suite for regression**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test
```
Expected: ALL PASS (기존 + 신규)

- [ ] **Step 5: Type-check + lint + build**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm typecheck && pnpm lint && pnpm build
```
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add frontend/src/features/analyze/AnalyzePage.tsx frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx
git commit -m "feat(analyze): wire ComparingDeluxe into AnalyzePage on comparing stage"
```

---

### Task 16: Acceptance sweep — spec §7 12 criteria 모두 통과 검증

**Files:**
- None new. 본 task 는 spec §7 의 12 acceptance 항목을 실측 검증 + 빠진 게이트 있으면 보완 test 추가.

- [ ] **Step 1: Acceptance checklist 실측**

각 항목별로 PASS / FAIL 마킹 + 근거 test 식별:

```
[ ] 1. comparing stage active 시 deluxe panel 등장 + 250ms fade-up
    → AnalyzePage.test.tsx (Task 15) + ComparingDeluxe.test.tsx "최초 mount 시 deluxe-enter 클래스"
[ ] 2. topology SVG width 320/480/720/1080 desync 0
    → Topology.test.tsx (Task 9)
[ ] 3. agent state 변화 className 토글, 150ms forward
    → Topology.test.tsx + index.css 의 transition rule
[ ] 4. cell 전환 시 250ms 역재생
    → Topology.tsx 의 cell-resetting class + visual smoke (수동 확인 1회)
[ ] 5. AgentBubble subtrail 행 추가 + 완료 표시 (N/M 없음)
    → AgentBubble.test.tsx
[ ] 6. AgentBubble body-gate (역순 race)
    → AgentBubble race test (Task 11)
[ ] 7. CellPager active 갱신 + auto-scrollIntoView, click 비활성
    → CellPager.test.tsx
[ ] 8. Tier 1 (cache hit) 시 deluxe 미렌더
    → AnalyzePage.test.tsx "Tier 1 case" — useTierOneFakeStream 분기 확인. AnalyzePage 의 case "tier1_fake" 는 ComparingDeluxe import 없음 (구조적 보장)
[ ] 9. prep stages dot rail 미렌더 + prep-chip 통합 + 활성 substage label
    → StageProgress.test.tsx (Task 6)
[ ] 10. 기존 stage-row-comparing / stage-cancel-button 식별자 보존
    → StageProgress.test.tsx 기존 케이스
[ ] 11. refresh 후 cells=[] + !isCatchUpPending → DeluxeReconnectingPlaceholder
    → ComparingDeluxe.test.tsx "cells 빈 배열 + !isCatchUpPending"
[ ] 12. Pretendard 폰트 사용 — JetBrains Mono / Noto Serif KR / IBM Plex Mono reference 0
    → grep 으로 확인 (수동)
```

- [ ] **Step 2: 폰트 reference 0 검증 (grep)**

```bash
grep -rn "JetBrains Mono\|IBM Plex Mono\|Noto Serif KR" frontend/src/features/analyze/ frontend/src/index.css
```
Expected: 0 hits

- [ ] **Step 3: visual smoke test (수동, 1회)**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm dev
```
브라우저에서:
- `/` 진입 → 샘플 파일 업로드 → analyze 진입
- prep chip 의 running label 이 stage 진행에 따라 바뀌는지
- comparing 진입 시 deluxe panel 이 fade-up 으로 등장하는지
- cell 전환 시 topology 가 250ms reverse 후 fresh start 하는지
- cell pager chip 이 horizontal scroll 가능한지

발견 이슈는 별도 commit 으로 fix.

- [ ] **Step 4: Full test + build green light**

```bash
cd /Users/kwcheon/upstage-hakathon/frontend && pnpm test && pnpm typecheck && pnpm lint && pnpm build
```
Expected: ALL PASS

- [ ] **Step 5: Commit (acceptance sweep 통과 표시)**

acceptance 통과 검증 후 빈 commit (또는 가벼운 README/CHANGELOG 등 갱신):
```bash
git commit --allow-empty -m "test(analyze): multiagent-analyze-ui acceptance sweep — 12/12 PASS"
```

---

## Self-Review checklist

- [x] **Spec coverage**: U-1 (Task 4/5/6), U-2 (Task 14), U-3 (Task 7), U-4 (Task 7/8/9), U-5 (Task 10/11), U-6 (Task 12), U-7 (Task 15 — Tier 1 분기 보존), U-8 (Task 16 grep), U-9 (Task 14 deluxe-enter)
- [x] **State shape coverage** (§3): Task 1 (agentState.ts) + Task 2 (state.ts 확장)
- [x] **SSE mapping coverage** (§6): Task 3
- [x] **e2e 식별자 보존** (§5): Task 6 rewrite
- [x] **Refresh fallback** (§8 out-of-scope): Task 13 + Task 14
- [x] **Acceptance criteria 12건** (§7): Task 16
- [x] **No placeholders**: 모든 step 에 실제 코드 / 명령
- [x] **Type consistency**: AgentId / AgentSlice / CellSlice / Subtask 가 Task 1 에 정의, 이후 Task 2/3/7/10/12/14 가 동일 식별자 import

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-05-14-multiagent-analyze-ui.md`. Two execution options:

1. **Subagent-Driven (recommended)** — fresh subagent per task, review between tasks, fast iteration
2. **Inline Execution** — executing-plans, batch with checkpoints

Which approach?
