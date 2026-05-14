# Multi-agent Analyze UI Mockup Fidelity Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** mockup v3 (`_mockup-multiagent-integrated-v3.html`) 와 현재 16 task implementation 간 디자인 격차 9건 해소. page-head 분리 + StageProgress horizontal dot rail + Topology v2 + CellPager cell-bar + AgentBubble v2 + DeluxeFoot v2 + U-5 결정 폐기 (N/M 복원) + IBM Plex Mono `@import` 제거 + backend cell-level emit 추가.

**Architecture:** 기존 SSE → sseMapper → analyzeReducer → state → component 흐름 유지. 컴포넌트 다수 재작성 (mockup CSS/DOM 1:1). agent state 의 Subtask interface 의 `current`/`total` 필드 활성화 + sseMapper 에 `agent_subtask_progress` event mapping 신설. backend `pipeline.py` 의 comparing 단계에 `_emit_compare_item_start/_done` 추가 (retrieving 패턴 그대로).

**Tech Stack:** React 18 + TS + Tailwind + lucide-react + vitest + @testing-library/react (frontend). FastAPI + pytest (backend).

**Spec SSOT:** `docs/superpowers/specs/2026-05-14-multiagent-analyze-ui-mockup-fidelity.md`
**Decision history:** `docs/superpowers/plans/DECISIONS.md` D-87
**Visual SSOT:** `docs/superpowers/specs/_mockup-multiagent-integrated-v3.html`

---

## File Structure

**신규 (1):**
- `frontend/src/features/analyze/AgentIcon.tsx` — 4 agent 의 SVG path icon component (mockup §line 706/744/782/820 추출)

**수정 (12):**
- `frontend/src/globals.css` — IBM Plex Mono `@import` 제거 + keyframes (liveblip, ipulse, bubble-halo, topo-halo, typing-dots) + .stage-row::before connector + .step-cell.active .dot::after pulse + Topology `.node`/`.edge` CSS 재작성 + AgentBubble `.msg-row`/`.avatar-wrap`/`.bubble*`/`.subtrail`/`.typing-dots`/`.bubble-check` CSS + DeluxeFoot `.deluxe-foot` CSS
- `frontend/src/features/analyze/AnalyzePage.tsx` — page-head 분리 (eyebrow + liveblip + h1 + cancel btn 우측 이동) + ComparingDeluxe 분기 유지
- `frontend/src/features/analyze/StageProgress.tsx` — 전면 재작성 (vertical row → horizontal dot rail). cancel btn 제거, PrepChip 유지, ProgressCounter 폐기. SHORT_LABEL mapping 추가
- `frontend/src/features/analyze/Topology.tsx` — topology-head 신설 + SVG defs (agent icon symbols + arrow markers) + node 의 halo r1/r2 명시 + check-bg/check-mark + name/role text + role 에 elapsed
- `frontend/src/features/analyze/CellPager.tsx` — cell-bar 헤드 신설 (title + small clause_ref) + cell-chips overflow 가로 스크롤 유지
- `frontend/src/features/analyze/AgentBubble.tsx` — avatar-wrap (halo ring1/ring2 + AgentIcon) + bubble-head (name + role + ts) + subtrail (ico + label + miniprog with current/total 복원) + bubble-body (judge dark, ref-d, typing-dots, placeholder)
- `frontend/src/features/analyze/ComparingDeluxe.tsx` — layout 정렬 (topology + cell-bar + thread + foot)
- `frontend/src/features/analyze/agentState.ts` — Subtask 에 applyAgentSubtaskProgress helper 추가
- `frontend/src/features/analyze/state.ts` — `AGENT_SUBTASK_PROGRESS` action + reducer case
- `frontend/src/features/analyze/sseMapper.ts` — `agent_subtask_progress` event mapping 추가 (기존 null 리턴 폐기)
- `backend/src/app/services/pipeline.py` — `_emit_compare_item_start/_done` + comparing loop hook
- `backend/tests/services/test_pipeline.py` — cell-level emit 검증

**테스트 (수정 다수):**
- `frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx` — page-head 식별자 + cancel btn 위치 검증
- `frontend/src/features/analyze/__tests__/StageProgress.test.tsx` — horizontal dot rail 검증 + ProgressCounter 폐기
- `frontend/src/features/analyze/__tests__/Topology.test.tsx` — topology-head + halo r1/r2 + check-bg + role text 검증
- `frontend/src/features/analyze/__tests__/CellPager.test.tsx` — cell-bar title/subtitle 검증
- `frontend/src/features/analyze/__tests__/AgentBubble.test.tsx` — avatar-wrap halo + miniprog current/total + bubble-body judge/placeholder/typing-dots 검증
- `frontend/src/features/analyze/__tests__/ComparingDeluxe.test.tsx` — layout 변경 반영
- `frontend/src/features/analyze/__tests__/agentState.test.ts` — applyAgentSubtaskProgress
- `frontend/src/features/analyze/__tests__/reducer.test.ts` — AGENT_SUBTASK_PROGRESS
- `frontend/src/features/analyze/__tests__/sseMapper.test.ts` — agent_subtask_progress mapping
- `backend/tests/services/test_pipeline.py` — comparing item_id emit

**Out of scope:**
- agent_* emit (backend multiagent loop / phases / orchestrator) — multiagent-harness plan 책임
- cache_key / sha256 / file size meta — backend emit 안 함, frontend 렌더 안 함
- ReportPage fidelity — spec-13 책임

---

## Task overview

| # | Task | 산출 |
|---|---|---|
| F1 | globals.css IBM Plex Mono `@import` 제거 + keyframes/pseudo 추가 | liveblip / ipulse / bubble-halo / topo-halo / typing-dots / stage-row::before / step-cell.active .dot::after |
| F2 | agentState + state + sseMapper 에 `agent_subtask_progress` mapping 부활 (U-5 폐기) | applyAgentSubtaskProgress + AGENT_SUBTASK_PROGRESS action + reducer + sseMapper case |
| F3 | StageProgress 전면 재작성 (horizontal dot rail) + 테스트 rewrite | .stage-rail / .stage-rail-head / .stage-row grid-cols-6 / SHORT_LABEL / cancel/ProgressCounter 폐기 |
| F4 | AnalyzePage page-head 분리 (cancel btn 우측 이동) + 테스트 | <PageHead /> 또는 inline + data-testid="page-head" + stage-cancel-button 이동 |
| F5 | AgentIcon component (4 agent SVG paths) + 테스트 | AgentIcon.tsx 신규 |
| F6 | Topology v2 (head + defs + halo r1/r2 + check-bg + role text) + 테스트 | topology-head + agent icon symbols + node/edge CSS 재작성 |
| F7 | CellPager v2 (cell-bar title + subtitle) + 테스트 | cell-bar wrapper + cb-title + cell-chips |
| F8 | AgentBubble v2 (avatar-wrap + halo + AgentIcon + miniprog 복원 + judge dark + typing-dots + placeholder) + 테스트 | msg-row / avatar-wrap / bubble-head / subtrail / bubble-body / bubble-check |
| F9 | DeluxeFoot v2 + ComparingDeluxe layout 정렬 + 테스트 | toolCallCount + verifierState + deluxe-foot CSS |
| B1 | backend pipeline.py comparing stage cell-level emit + 테스트 | _emit_compare_item_start/_done + ProgressEvent (item_id/item_label/item_status/item_substep) |
| Z1 | Acceptance sweep — visual smoke + grep 갱신 + 전체 회귀 | 9 fidelity criteria 통과 + pnpm test/typecheck/lint/build green |

(F = frontend, B = backend, Z = closing)

---

### Task F1: globals.css IBM Plex Mono `@import` 제거 + keyframes/pseudo 추가

**Files:**
- Modify: `frontend/src/globals.css`

- [ ] **Step 1: 첫 줄의 IBM Plex Mono `@import` 제거**

`frontend/src/globals.css` line 1 의:
```css
@import url("https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&display=swap");
```
→ 완전 삭제. Pretendard 5 weight 가 line 7-45 에 `@font-face` 로 정의되어 있어 mono 분위기는 `font-feature-settings: "tnum","ss03"` 로 대체.

- [ ] **Step 2: globals.css 끝에 mockup-fidelity keyframes / pseudo 추가**

```css
/* mockup v3 fidelity — shared keyframes/pseudo */
@keyframes liveblip {
  0% { box-shadow: 0 0 0 0 rgba(2,132,199,0.45); }
  100% { box-shadow: 0 0 0 10px rgba(2,132,199,0); }
}
.liveblip { animation: liveblip 1.6s ease-out infinite; }

@keyframes ipulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(0.7); }
}

.stage-row { position: relative; }
.stage-row::before {
  content: ""; position: absolute;
  left: 14px; right: 14px; top: 9px;
  height: 1px; background: #E2E8F0;
  z-index: 0;
}
.step-cell.active .dot::after {
  content: ""; width: 8px; height: 8px;
  border-radius: 50%; background: #fff;
  animation: ipulse 1.4s ease-in-out infinite;
}

@keyframes bubble-halo {
  0% { transform: scale(1); opacity: 0.5; }
  100% { transform: scale(1.4); opacity: 0; }
}

@keyframes topo-halo {
  0%, 100% { transform: scale(1); opacity: 0.6; }
  50% { transform: scale(1.12); opacity: 1; }
}

@keyframes typing-dots {
  0%, 100% { opacity: 0.3; transform: translateY(0); }
  50% { opacity: 1; transform: translateY(-2px); }
}
```

(기존 T8 의 `.topology-node` / `.topology-edge` 셀렉터는 본 plan F6 에서 `.node` / `.edge` 로 교체.)

- [ ] **Step 3: grep 검증**

```bash
cd /Users/kwcheon/upstage-hakathon/.claude/worktrees/multiagent-analyze-ui && grep -rn "IBM[+ ]Plex[+ ]Mono\|JetBrains[+ ]Mono\|Noto[+ ]Serif[+ ]KR" frontend/src/ frontend/index.html 2>&1
```
Expected: 0 hits (exit code 1 or 2).

- [ ] **Step 4: Run test (regression 확인)**

```bash
cd /Users/kwcheon/upstage-hakathon/.claude/worktrees/multiagent-analyze-ui/frontend && pnpm test --run
```
Expected: 기존 테스트 모두 PASS (CSS 만 변경, 컴포넌트 동작 미변경).

- [ ] **Step 5: Commit**

```bash
git add frontend/src/globals.css
git commit -m "fix(analyze/globals): drop IBM Plex Mono @import + add mockup-fidelity keyframes/pseudo"
```

---

### Task F2: agentState + state + sseMapper — `agent_subtask_progress` mapping 부활 (U-5 폐기)

**Files:**
- Modify: `frontend/src/features/analyze/agentState.ts`
- Modify: `frontend/src/features/analyze/state.ts`
- Modify: `frontend/src/features/analyze/sseMapper.ts`
- Modify: `frontend/src/features/analyze/__tests__/agentState.test.ts`
- Modify: `frontend/src/features/analyze/__tests__/reducer.test.ts`
- Modify: `frontend/src/features/analyze/__tests__/sseMapper.test.ts`

- [ ] **Step 1: agentState.ts 에 applyAgentSubtaskProgress 추가**

```ts
export function applyAgentSubtaskProgress(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; subtask_id: string; current: number; total: number },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({
      ...a,
      subtasks: a.subtasks.map((s) =>
        s.id === e.subtask_id ? { ...s, current: e.current, total: e.total } : s,
      ),
    })),
  );
}
```

테스트 (`agentState.test.ts` 끝에 추가):
```ts
test("applyAgentSubtaskProgress 는 current/total 만 set", () => {
  let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
  cells = applyAgentStarted(cells, { cell_id: "c1", agent_id: "verifier", started_at: 0 });
  cells = applyAgentSubtaskStarted(cells, {
    cell_id: "c1", agent_id: "verifier", subtask_id: "scan_terms", label: "x",
  });
  cells = applyAgentSubtaskProgress(cells, {
    cell_id: "c1", agent_id: "verifier", subtask_id: "scan_terms", current: 3, total: 5,
  });
  const sub = cells[0]?.agents.verifier.subtasks[0];
  expect(sub?.current).toBe(3);
  expect(sub?.total).toBe(5);
  expect(sub?.status).toBe("running");
});
```

- [ ] **Step 2: state.ts 의 AnalyzeEvent 에 AGENT_SUBTASK_PROGRESS 추가 + reducer 양쪽 분기**

`AnalyzeEvent` union:
```ts
| { type: "AGENT_SUBTASK_PROGRESS"; cell_id: string; agent_id: AgentId; subtask_id: string; current: number; total: number }
```

streaming / cancel_requested reducer 끝에:
```ts
if (event.type === "AGENT_SUBTASK_PROGRESS") {
  return { ...state, cells: applyAgentSubtaskProgress(state.cells, event) };
}
```

reducer.test.ts 끝에 케이스 추가 (current/total 갱신 확인).

- [ ] **Step 3: sseMapper.ts 의 `agent_subtask_progress` case 를 null 에서 AGENT_SUBTASK_PROGRESS action 으로 교체**

기존:
```ts
case "agent_subtask_progress":
  return null;
```

신규 (T16 의 inline AgentSubtaskProgressEvent interface 활용):
```ts
case "agent_subtask_progress":
  return {
    type: "AGENT_SUBTASK_PROGRESS",
    cell_id: tagged.cell_id,
    agent_id: tagged.agent_id as AgentId,
    subtask_id: tagged.subtask_id,
    current: tagged.current,
    total: tagged.total,
  };
```

`TaggedSseEvent` 의 `{ type: "agent_subtask_progress" }` 도 풀 interface intersection 으로 보강:
```ts
| (AgentSubtaskProgressEvent & { type: "agent_subtask_progress" })
```
(events.ts 의 인터페이스가 있어야. 현재 main 의 generated events.ts 에 `AgentSubtaskProgressEvent` 가 이미 정의됨 — line 282-292 부근. 확인 후 import.)

sseMapper.test.ts 의 기존 "agent_subtask_progress 는 무시 (null reducer action)" 테스트를:
```ts
test("agent_subtask_progress 매핑 = AGENT_SUBTASK_PROGRESS", () => {
  const action = mapSseEventToAction({
    type: "agent_subtask_progress",
    seq: 15,
    cell_id: "c1",
    agent_id: "verifier",
    subtask_id: "scan_terms",
    current: 3,
    total: 5,
  } as unknown as SseEvent);
  expect(action).toEqual({
    type: "AGENT_SUBTASK_PROGRESS",
    cell_id: "c1",
    agent_id: "verifier",
    subtask_id: "scan_terms",
    current: 3,
    total: 5,
  });
});
```

- [ ] **Step 4: 전체 test PASS 확인**

```bash
cd /Users/kwcheon/upstage-hakathon/.claude/worktrees/multiagent-analyze-ui/frontend && pnpm test --run
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/agentState.ts \
  frontend/src/features/analyze/state.ts \
  frontend/src/features/analyze/sseMapper.ts \
  frontend/src/features/analyze/__tests__/agentState.test.ts \
  frontend/src/features/analyze/__tests__/reducer.test.ts \
  frontend/src/features/analyze/__tests__/sseMapper.test.ts
git commit -m "feat(analyze): restore agent_subtask_progress mapping — U-5 deprecated per D-87"
```

---

### Task F3: StageProgress 전면 재작성 (horizontal dot rail)

**Files:**
- Modify: `frontend/src/features/analyze/StageProgress.tsx`
- Modify: `frontend/src/features/analyze/__tests__/StageProgress.test.tsx`
- Modify: `frontend/src/globals.css` (stage-rail / step-cell CSS 추가)

- [ ] **Step 1: globals.css 에 stage-rail / step-cell CSS 추가**

spec §3 의 CSS 블록을 globals.css 끝에 추가 (F1 의 keyframes/pseudo 와 중복 없이):
```css
.stage-rail {
  background: #fff; border: 1px solid #E2E8F0;
  border-radius: 14px; padding: 18px 22px;
  margin-bottom: 18px;
  box-shadow: 0 1px 0 rgba(15,23,42,0.03);
}
.stage-rail-head { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.stage-rail-progress { margin-left: auto; font-size: 12px; color: #1E293B; letter-spacing: 0.02em; font-feature-settings: "tnum","ss03"; }
.stage-rail-progress strong { color: #0F172A; font-weight: 700; }

.stage-row { display: grid; grid-template-columns: repeat(6, 1fr); align-items: center; gap: 0; }
.step-cell { display: flex; flex-direction: column; align-items: center; gap: 8px; position: relative; z-index: 1; }
.step-cell .dot {
  width: 18px; height: 18px; border-radius: 50%;
  background: #fff; border: 1.5px solid #CBD5E1;
  display: grid; place-items: center;
}
.step-cell.done .dot { background: #047857; border-color: #047857; }
.step-cell.active .dot { background: #0F172A; border-color: #0F172A; box-shadow: 0 0 0 4px rgba(15,23,42,0.08); }
.step-cell .lbl { font-size: 11px; font-weight: 500; color: #94A3B8; letter-spacing: 0.02em; }
.step-cell.done .lbl { color: #64748B; }
.step-cell.active .lbl { color: #0F172A; font-weight: 700; }

.eyebrow {
  font-size: 10.5px; font-weight: 600;
  letter-spacing: 0.22em; text-transform: uppercase;
  color: #64748B;
  font-feature-settings: "tnum","ss03";
}
.cancel-btn {
  background: transparent; border: 1px solid #CBD5E1;
  color: #475569; font-size: 13px; font-weight: 500;
  padding: 8px 14px; border-radius: 999px;
  cursor: pointer; flex: 0 0 auto;
}
.cancel-btn:hover { color: #B91C1C; border-color: #FEE2E2; background: #FEF2F2; }
.cancel-btn:disabled { opacity: 0.5; cursor: not-allowed; }
```

- [ ] **Step 2: StageProgress.tsx 전면 재작성**

기존 `STAGE_ORDER` 사용처 모두 제거. `PREP_STAGES` / `DISPLAYED_STAGES` 유지 (export 도 유지). Header / Footer / ItemDrilldown / ProgressCounter 모두 제거 (cancel btn 은 F4 의 page-head 로 이동, ItemDrilldown 은 폐기).

```tsx
import { Check, Loader2 } from "lucide-react";

import { STAGE_LABEL_FALLBACK } from "@/i18n/stage-labels";

import type { AnalyzeState, JobStage } from "./state";

export type StageProgressState = Extract<
  AnalyzeState,
  { status: "streaming" | "cancel_requested" | "tier1_fake" }
>;

type Props = { state: StageProgressState };

export const PREP_STAGES: readonly JobStage[] = [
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

const SHORT_LABEL: Record<JobStage, string> = {
  queued: "queued",
  format_conversion: "format",
  validate_post_conversion: "validate",
  parsing: "parsing",
  extracting: "extract",
  classifying: "classify",
  retrieving: "retrieve",
  comparing: "comparing",
  assembling: "assemble",
  done: "done",
};

type RowStatus = "pending" | "running" | "done";

export function StageProgress({ state }: Props) {
  const isPrep = PREP_STAGES.includes(state.stage);
  const currentDisplayedIdx = isPrep ? -1 : DISPLAYED_STAGES.indexOf(state.stage);
  return (
    <div className="stage-rail">
      <div className="stage-rail-head">
        <span className="eyebrow">pipeline</span>
        <PrepChip state={state} />
        {!isPrep && currentDisplayedIdx >= 0 && (
          <span className="stage-rail-progress">
            <strong>{currentDisplayedIdx + 1}</strong> / {DISPLAYED_STAGES.length} · {state.stage}
          </span>
        )}
      </div>
      <div className="stage-row">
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
            <div
              key={s}
              data-testid={`stage-row-${s}`}
              data-status={status}
              className={`step-cell ${status === "running" ? "active" : status}`}
              title={STAGE_LABEL_FALLBACK[s]}
            >
              <div className="dot" />
              <div className="lbl">{SHORT_LABEL[s]}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function PrepChip({ state }: { state: StageProgressState }) {
  const isPrep = PREP_STAGES.includes(state.stage);
  const status: "running" | "done" = isPrep ? "running" : "done";
  const activeStage = isPrep ? state.stage : undefined;
  const durationMs = "prep_duration_ms" in state ? state.prep_duration_ms : null;
  const durationLabel = durationMs !== null ? `${(durationMs / 1000).toFixed(1)}s` : "";

  return (
    <span
      data-testid="prep-chip"
      data-status={status}
      data-active-stage={activeStage}
      className={
        "inline-flex items-center gap-2 px-2.5 py-1 rounded-full text-xs " +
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
    </span>
  );
}
```

- [ ] **Step 3: StageProgress.test.tsx rewrite (horizontal dot rail 검증 + ProgressCounter 폐기)**

기존 6 row 검증 / prep-chip 케이스 유지 + 추가:
```tsx
test("stage-row 가 horizontal grid layout (grid-cols-6)", () => {
  const { container } = render(<StageProgress state={streamingState("retrieving")} />);
  const row = container.querySelector(".stage-row");
  expect(row).toBeTruthy();
  expect(row?.className).toMatch(/stage-row/);
  const cells = row?.querySelectorAll(".step-cell");
  expect(cells?.length).toBe(6);
});

test("stage-rail-progress 가 head 우측 N/6 표기", () => {
  render(<StageProgress state={streamingState("comparing")} />);
  expect(screen.getByText(/5/)).toBeInTheDocument();
  expect(screen.getByText(/\/ 6/)).toBeInTheDocument();
  expect(screen.getByText(/comparing/)).toBeInTheDocument();
});

test("cancel button 은 StageProgress 안에 없음", () => {
  render(<StageProgress state={streamingState("comparing")} />);
  expect(screen.queryByTestId("stage-cancel-button")).toBeNull();
});

test("ItemDrilldown 폐기 — stage-row-retrieving 안 item-drilldown 미렌더", () => {
  render(<StageProgress state={streamingState("retrieving")} />);
  expect(screen.queryByTestId("item-drilldown")).toBeNull();
});
```

기존 9-row / ItemDrilldown 의존 케이스는 제거 (이미 T6 에서 6-row 로 갱신, 본 task 에서 ItemDrilldown 검증도 제거).

기존 props onCancel/cancelling/tier1 도 제거 (page-head 로 이동). caller 인 AnalyzePage.tsx 도 props 시그니처 맞춰 호출 (F4 에서 처리).

- [ ] **Step 4: typecheck — AnalyzePage 의 StageProgress 호출 시그니처 변화로 fail 가능. F4 에서 같이 fix. 일단 본 task 의 test 만 PASS 확인**

```bash
cd /Users/kwcheon/upstage-hakathon/.claude/worktrees/multiagent-analyze-ui/frontend && pnpm test -- src/features/analyze/__tests__/StageProgress.test.tsx --run
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/StageProgress.tsx \
  frontend/src/features/analyze/__tests__/StageProgress.test.tsx \
  frontend/src/globals.css
git commit -m "feat(analyze): rewrite StageProgress as horizontal 6-dot rail per mockup v3"
```

---

### Task F4: AnalyzePage page-head 분리 + cancel btn 우측 이동

**Files:**
- Modify: `frontend/src/features/analyze/AnalyzePage.tsx`
- Modify: `frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx`

- [ ] **Step 1: AnalyzePage.tsx 의 streaming / cancel_requested case 안에 PageHead 분리**

기존 case 안에서 StageProgress 가 호출되던 자리 위에:
```tsx
<div data-testid="page-head" className="flex items-end justify-between gap-6 mb-7 pb-[22px] border-b border-slate-200">
  <div>
    <div className="eyebrow flex items-center gap-2.5 mb-2">
      <span className="w-1.5 h-1.5 rounded-full bg-blue-600 liveblip" />
      분석 진행 중 · MULTI-AGENT HARNESS
    </div>
    <h1 className="text-[26px] font-bold tracking-[-0.025em] text-slate-900 m-0">
      {state.fileName ?? "업로드한 파일"}
    </h1>
  </div>
  {!tier1 && (
    <button
      type="button"
      data-testid="stage-cancel-button"
      onClick={cancel}
      disabled={cancelling}
      className="cancel-btn"
    >
      {cancelling ? "취소 중..." : "분석 취소"}
    </button>
  )}
</div>
<StageProgress state={state} />
{state.stage === "comparing" && (
  <ComparingDeluxe ... />
)}
```

`state.fileName` 이 타입에 없으면 (현재 streaming variant 에 fileName 필드 없음) 추가하거나 fallback 만. 기존 StageProgress Header 의 `state.fileName` 참조 패턴 그대로 이식.

`tier1` 변수: 기존 AnalyzePage 에서 status 따라 결정. tier1_fake 케이스에서는 page-head 의 cancel btn 미렌더.

- [ ] **Step 2: AnalyzePage.test.tsx 갱신**

기존 stage-cancel-button 위치 검증을 page-head 안으로 이동:
```tsx
test("streaming 단계에서 page-head 우측에 cancel btn 노출", () => {
  // ... mock useAnalyze with status="streaming"
  expect(screen.getByTestId("page-head")).toBeInTheDocument();
  expect(screen.getByTestId("stage-cancel-button")).toBeInTheDocument();
  // cancel btn 의 부모가 page-head 안인지 확인
  const cancelBtn = screen.getByTestId("stage-cancel-button");
  expect(cancelBtn.closest('[data-testid="page-head"]')).toBeTruthy();
});

test("tier1_fake 상태에서는 cancel btn 미렌더", () => {
  // ... mock useAnalyze with status="tier1_fake"
  expect(screen.queryByTestId("stage-cancel-button")).toBeNull();
});
```

ComparingDeluxe mock 케이스 유지 (기존 T15 패턴).

- [ ] **Step 3: typecheck + 전체 test PASS**

```bash
cd /Users/kwcheon/upstage-hakathon/.claude/worktrees/multiagent-analyze-ui/frontend && pnpm typecheck && pnpm test --run
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/features/analyze/AnalyzePage.tsx \
  frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx
git commit -m "feat(analyze): split page-head with eyebrow/liveblip/h1 + move cancel btn to top-right"
```

---

### Task F5: AgentIcon component (4 agent SVG paths)

**Files:**
- Create: `frontend/src/features/analyze/AgentIcon.tsx`
- Create: `frontend/src/features/analyze/__tests__/AgentIcon.test.tsx`

- [ ] **Step 1: AgentIcon.tsx 생성**

mockup §line 706/744/782/820 의 SVG path 4종을 component 화:

```tsx
import type { AgentId } from "./agentState";

const PATHS: Record<AgentId, React.ReactNode> = {
  a: <path d="M12 3v18M3 8h18M5 12l3 6 3-6M13 12l3 6 3-6" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />,
  b: <path d="M4 20V8M10 20V4M16 20v-9M22 20H2" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />,
  judge: <path d="M12 3v9M5 7l14 5M5 12l14 5M9 21h6M12 12v9" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />,
  verifier: (
    <>
      <path d="M12 3l8 4v5c0 5-3.5 8-8 9-4.5-1-8-4-8-9V7l8-4z" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinejoin="round" />
      <path d="M8.5 12l2.5 2.5 4.5-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
    </>
  ),
};

export function AgentIcon({ agentId, size = 18 }: { agentId: AgentId; size?: number }) {
  return (
    <svg
      data-testid={`agent-icon-${agentId}`}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      {PATHS[agentId]}
    </svg>
  );
}
```

- [ ] **Step 2: AgentIcon.test.tsx**

```tsx
import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";
import { AgentIcon } from "../AgentIcon";

describe("AgentIcon", () => {
  test.each(["a", "b", "judge", "verifier"] as const)("agent %s SVG 렌더 (data-testid 매칭)", (id) => {
    render(<AgentIcon agentId={id} />);
    expect(screen.getByTestId(`agent-icon-${id}`)).toBeInTheDocument();
  });

  test("size prop 적용", () => {
    const { container } = render(<AgentIcon agentId="a" size={32} />);
    const svg = container.querySelector("svg");
    expect(svg?.getAttribute("width")).toBe("32");
  });
});
```

- [ ] **Step 3: Test + Commit**

```bash
cd /Users/kwcheon/upstage-hakathon/.claude/worktrees/multiagent-analyze-ui/frontend && pnpm test -- src/features/analyze/__tests__/AgentIcon.test.tsx --run
git add frontend/src/features/analyze/AgentIcon.tsx frontend/src/features/analyze/__tests__/AgentIcon.test.tsx
git commit -m "feat(analyze): add AgentIcon component with 4 agent SVG paths"
```

---

### Task F6: Topology v2 (head + defs + halo r1/r2 + check-bg + role text)

**Files:**
- Modify: `frontend/src/features/analyze/Topology.tsx`
- Modify: `frontend/src/features/analyze/__tests__/Topology.test.tsx`
- Modify: `frontend/src/globals.css` (기존 `.topology-node`/`.topology-edge` 셀렉터 삭제 + `.node`/`.edge` 신규 추가)

- [ ] **Step 1: globals.css 의 기존 topology CSS 블록 제거 + spec §4 의 `.node`/`.edge` CSS 추가**

기존 (T8 의 `.topology-node`/`.topology-edge` 블록) 삭제. spec §4 의 `.topology`/`.topology-head`/`.topology-meta`/`.topo-svg`/`.node`/`.edge` CSS 블록을 globals.css 끝에 추가. cell-resetting CSS 도 셀렉터 갱신.

- [ ] **Step 2: Topology.tsx 의 SVG defs + node 구조 갱신**

기존 `<svg className="topology-svg">` → `<svg className="topo-svg">`. 그 안에 `<defs>` (agent symbols + arrow markers) 추가. 각 `<g>` 의 `className` 을 `node ${id} ${state}` 로 (kebab 폐기).

`active` state 시 `<circle className="halo-r2" r={36} />` + `<circle className="halo-r1" r={48} />` 두 개 명시적 추가.
`done` state 시 `<circle className="check-bg" cx={17} cy={-17} r={7} />` + `<path className="check-mark" d="..." />`.

text name (y=44) + text role (y=58, with elapsed). `formatRole(id, cell)` helper:
```ts
function formatRole(id: AgentId, cell: CellSlice): string {
  const agent = cell.agents[id];
  const baseRoleByStatus = {
    a: { pending: "법무 · 표준", running: "분석 중...", done: "법무", failed: "법무" },
    b: { pending: "실무 · 통계+판례", running: "분석 중...", done: "실무", failed: "실무" },
    judge: { pending: "종합 판단", running: "판단 중...", done: "종합", failed: "종합" },
    verifier: { pending: "법적 해석 검사", running: "검사 중", done: "검사", failed: "검사 실패" },
  } as const;
  const base = baseRoleByStatus[id][agent.status];
  if (agent.status === "done" && agent.duration_ms !== undefined) {
    return `${base} · ${(agent.duration_ms / 1000).toFixed(1)}s`;
  }
  return base;
}
```

topology-head:
```tsx
<div className="topology-head">
  <span className="eyebrow">Multi-agent topology · cell {activeIdx + 1} of {cellTotal}</span>
  <div className="topology-meta">
    elapsed <strong>{elapsedSec.toFixed(1)}s</strong> · 4 agent
  </div>
</div>
```

`activeIdx`/`cellTotal`/`elapsedSec` 은 ComparingDeluxe 에서 props 로 받음 (Topology 가 cells 전체 컨텍스트 알 필요 있음 → props 시그니처 확장):

```tsx
interface Props {
  cell: CellSlice;
  activeIdx: number;       // 0-based
  cellTotal: number;
  elapsedSec: number;
}
```

기존 cell.cell_id 비교 reset 로직 (T8) 유지 — cell-resetting className 토글 unchanged.

- [ ] **Step 3: Topology.test.tsx 갱신**

기존 4 케이스 + width stress 4 케이스 유지. 신규 케이스:
```tsx
test("topology-head 에 'cell N of M' 표기", () => {
  render(<Topology cell={cellWith(...)} activeIdx={1} cellTotal={5} elapsedSec={18.1} />);
  expect(screen.getByText(/cell 2 of 5/)).toBeInTheDocument();
  expect(screen.getByText(/18\.1s/)).toBeInTheDocument();
});

test("running agent 의 halo r1/r2 SVG circle 노출", () => {
  const cell = cellWith((a) => ({ ...a, a: { ...a.a, status: "running", started_at: 0 } }));
  const { container } = render(<Topology cell={cell} activeIdx={0} cellTotal={1} elapsedSec={0} />);
  const node = container.querySelector('[data-testid="topology-node-a"]');
  expect(node?.querySelector(".halo-r1")).toBeTruthy();
  expect(node?.querySelector(".halo-r2")).toBeTruthy();
});

test("done agent 의 check-bg circle + check-mark path 노출", () => {
  const cell = cellWith((a) => ({ ...a, a: { ...a.a, status: "done", duration_ms: 4200 } }));
  const { container } = render(<Topology cell={cell} activeIdx={0} cellTotal={1} elapsedSec={4.2} />);
  const node = container.querySelector('[data-testid="topology-node-a"]');
  expect(node?.querySelector(".check-bg")).toBeTruthy();
  expect(node?.querySelector(".check-mark")).toBeTruthy();
});

test("done agent role text 에 elapsed 표기", () => {
  const cell = cellWith((a) => ({ ...a, a: { ...a.a, status: "done", duration_ms: 4200 } }));
  const { container } = render(<Topology cell={cell} activeIdx={0} cellTotal={1} elapsedSec={4.2} />);
  const node = container.querySelector('[data-testid="topology-node-a"]');
  const roleText = node?.querySelector("text.role")?.textContent;
  expect(roleText).toContain("4.2s");
});
```

기존 width stress test 의 props 도 신규 시그니처에 맞춰 갱신 (`activeIdx={0} cellTotal={1} elapsedSec={0}`).

- [ ] **Step 4: PASS + Commit**

```bash
git add frontend/src/features/analyze/Topology.tsx \
  frontend/src/features/analyze/__tests__/Topology.test.tsx \
  frontend/src/globals.css
git commit -m "feat(analyze): Topology v2 — head + agent icon symbols + halo r1/r2 + check-bg + role w/ elapsed"
```

---

### Task F7: CellPager v2 (cell-bar title + clause_ref subtitle)

**Files:**
- Modify: `frontend/src/features/analyze/CellPager.tsx`
- Modify: `frontend/src/features/analyze/__tests__/CellPager.test.tsx`
- Modify: `frontend/src/globals.css` (.cell-bar / .cb-title / .cell-chip CSS)

- [ ] **Step 1: globals.css 에 cell-bar CSS 추가**

spec §5 의 CSS 블록 추가 (`.cell-bar`, `.cb-title`, `.cell-chips`, `.cell-chip`, `.marker`).

- [ ] **Step 2: CellPager.tsx 갱신 — cell-bar wrapper 추가**

기존 props 에 `activeCell` 추가:
```tsx
interface Props {
  cells: CellSlice[];
  activeIndex: number | null;
  activeCell: CellSlice | null;
}

export function CellPager({ cells, activeIndex, activeCell }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  useEffect(() => { ... auto-scrollIntoView 유지 ... }, [activeIndex]);

  return (
    <div data-testid="cell-bar" className="cell-bar">
      {activeCell && (
        <div className="cb-title">
          {activeCell.title}
          <small>{activeCell.clause_ref}</small>
        </div>
      )}
      <div ref={containerRef} data-testid="cell-pager" className="cell-chips">
        {cells.map((c, i) => {
          const status = i === activeIndex ? "active" : c.status === "done" ? "done" : "pending";
          return (
            <div
              key={c.cell_id}
              data-testid={`cell-chip-${i}`}
              data-status={status}
              className={`cell-chip ${status}`}
            >
              <span className="marker" />
              {i + 1}
            </div>
          );
        })}
      </div>
    </div>
  );
}
```

- [ ] **Step 3: CellPager.test.tsx 갱신**

기존 5 케이스에 신규 추가:
```tsx
test("cell-bar 의 cb-title 에 active cell title + clause_ref subtitle 노출", () => {
  const cells = [cell(0, "running")];
  render(<CellPager cells={cells} activeIndex={0} activeCell={cells[0]} />);
  expect(screen.getByText("cell 0")).toBeInTheDocument();
  expect(screen.getByText("§0")).toBeInTheDocument();
  expect(screen.getByTestId("cell-bar")).toBeInTheDocument();
});

test("activeCell=null 시 cb-title 미렌더", () => {
  render(<CellPager cells={[cell(0, "done")]} activeIndex={null} activeCell={null} />);
  expect(screen.getByTestId("cell-bar")).toBeInTheDocument();
  expect(screen.queryByText("cell 0")).toBeNull();
});
```

caller (ComparingDeluxe) 가 activeCell 을 props 로 넘기도록 F9 에서 갱신.

기존 테스트의 `<CellPager>` 호출 모두 activeCell prop 추가 (테스트 fixture cell 그대로).

- [ ] **Step 4: PASS + Commit**

```bash
git add frontend/src/features/analyze/CellPager.tsx \
  frontend/src/features/analyze/__tests__/CellPager.test.tsx \
  frontend/src/globals.css
git commit -m "feat(analyze): CellPager v2 — add cell-bar with active title + clause_ref subtitle"
```

---

### Task F8: AgentBubble v2 (avatar-wrap + halo + AgentIcon + miniprog + judge dark + typing-dots)

**Files:**
- Modify: `frontend/src/features/analyze/AgentBubble.tsx`
- Modify: `frontend/src/features/analyze/__tests__/AgentBubble.test.tsx`
- Modify: `frontend/src/globals.css` (msg-row / avatar-wrap / bubble / subtrail / typing-dots CSS)

- [ ] **Step 1: globals.css 에 AgentBubble CSS 추가**

spec §6 의 CSS 블록 (`.msg-row`, `.avatar-wrap`, `.avatar-halo`, `.avatar`, `.bubble*`, `.subtrail*`, `.bubble-body*`, `.typing-dots`, `.bubble-check`) 모두 추가.

- [ ] **Step 2: AgentBubble.tsx 재작성**

기존 React 컴포넌트를 spec §6 의 DOM 구조로 전면 교체. `AgentIcon` (F5) import. avatar-wrap halo ring1/ring2 + AgentIcon. bubble-head ts (duration 또는 "..."). subtrail 의 miniprog 에 done 시 `{duration_ms}ms`, running 시 `{current} / {total}` (current/total 모두 있을 때만). bubble-body 분기 (judge dark / placeholder / typing-dots / 정상).

`MessageBody` 는 기존 패턴 유지 + body 안 `<strong>` 같은 ref 강조는 `<span className="ref-d">` 로 mapping 가능하면 추가 (단순 케이스는 fallback 으로 raw text).

- [ ] **Step 3: AgentBubble.test.tsx 갱신**

기존 8 케이스 (race 2 포함) 유지 + 신규:
```tsx
test("avatar-wrap 에 ring1/ring2 halo 노출 (running active 시)", () => {
  const agent = { ...baseAgents.a, status: "running" as const, started_at: 1 };
  const { container } = render(<AgentBubble agentId="a" agent={agent} />);
  const wrap = container.querySelector(".avatar-wrap");
  expect(wrap?.className).toContain("active");
  expect(wrap?.querySelector(".avatar-halo.ring1")).toBeTruthy();
  expect(wrap?.querySelector(".avatar-halo.ring2")).toBeTruthy();
});

test("AgentIcon SVG 가 avatar 안 렌더", () => {
  render(<AgentBubble agentId="judge" agent={baseAgents.judge} />);
  expect(screen.getByTestId("agent-icon-judge")).toBeInTheDocument();
});

test("subtrail running 행에 current/total miniprog 노출 (U-5 폐기)", () => {
  const agent = {
    ...baseAgents.verifier,
    status: "running" as const,
    subtasks: [{ id: "scan", label: "비교 사실 외 단정 표현 스캔", status: "running" as const, current: 3, total: 5 }],
  };
  render(<AgentBubble agentId="verifier" agent={agent} />);
  expect(screen.getByText("3")).toBeInTheDocument();
  expect(screen.getByText(/\/ 5/)).toBeInTheDocument();
});

test("judge done body 가 .bubble-body.judge 클래스 (어두운 배경)", () => {
  const agent = { ...baseAgents.judge, status: "done" as const, duration_ms: 5000, message: { summary: "차이 있음" } };
  const { container } = render(<AgentBubble agentId="judge" agent={agent} />);
  const body = container.querySelector('[data-testid="agent-bubble-body-judge"]');
  expect(body?.className).toContain("judge");
});

test("running 상태에서 message 없음 → typing-dots 노출", () => {
  const agent = { ...baseAgents.a, status: "running" as const, started_at: 1 };
  const { container } = render(<AgentBubble agentId="a" agent={agent} />);
  expect(container.querySelector(".typing-dots")).toBeTruthy();
});

test("done + message 없음 → placeholder + 'Loader2'", () => {
  const agent = { ...baseAgents.a, status: "done" as const, duration_ms: 1000 };
  render(<AgentBubble agentId="a" agent={agent} />);
  expect(screen.getByTestId("agent-bubble-placeholder-a")).toHaveTextContent("결과 정리 중");
});
```

기존 케이스 일부는 신규 DOM 구조에 맞춰 검증 selector 수정 (예: `.bubble-name`, `.bubble-role` 등).

- [ ] **Step 4: PASS + Commit**

```bash
git add frontend/src/features/analyze/AgentBubble.tsx \
  frontend/src/features/analyze/__tests__/AgentBubble.test.tsx \
  frontend/src/globals.css
git commit -m "feat(analyze): AgentBubble v2 — avatar halo + AgentIcon + miniprog + judge dark + typing-dots"
```

---

### Task F9: DeluxeFoot v2 + ComparingDeluxe layout 정렬

**Files:**
- Modify: `frontend/src/features/analyze/ComparingDeluxe.tsx`
- Modify: `frontend/src/features/analyze/__tests__/ComparingDeluxe.test.tsx`
- Modify: `frontend/src/globals.css` (.deluxe-foot CSS)

- [ ] **Step 1: globals.css 에 .deluxe-foot CSS 추가** (spec §7)

- [ ] **Step 2: ComparingDeluxe.tsx — layout 재정렬 + DeluxeFoot v2**

기존 ComparingDeluxe 의 layout:
```tsx
<div data-testid="comparing-deluxe" className="deluxe-enter bg-white border border-slate-200 rounded-xl p-5 mt-4">
  <Topology cell={activeCell} />
  <div className="mt-3 mb-3"><CellPager cells={cells} activeIndex={activeIndex} /></div>
  <div className="mt-3">{AGENT_ORDER.map(...)}</div>
  <DeluxeFoot activeCell={activeCell} />
</div>
```

→ 신규 구조:
```tsx
<div data-testid="comparing-deluxe" className="deluxe-enter bg-white border border-slate-200 rounded-2xl overflow-hidden mt-4 shadow-[0_24px_56px_-20px_rgba(15,23,42,0.12)]">
  <Topology cell={activeCell} activeIdx={activeIndex ?? cells.length - 1} cellTotal={cells.length} elapsedSec={elapsedSec} />
  <CellPager cells={cells} activeIndex={activeIndex} activeCell={activeCell} />
  <div className="px-5 py-4">
    {AGENT_ORDER.map((id) => <AgentBubble key={id} agentId={id} agent={activeCell.agents[id]} />)}
  </div>
  <DeluxeFoot cells={cells} activeCell={activeCell} elapsedSec={elapsedSec} />
</div>
```

`DeluxeFoot` 재작성:
```tsx
function DeluxeFoot({ cells, activeCell, elapsedSec }: { cells: CellSlice[]; activeCell: CellSlice; elapsedSec: number }) {
  const toolCallCount = cells.reduce(
    (n, c) => n + Object.values(c.agents).reduce(
      (m, a) => m + a.subtasks.filter((s) => s.label.toLowerCase().includes("tool")).length,
      0,
    ),
    0,
  );
  const verifierStatus = activeCell.agents.verifier.status;
  const verifierState =
    verifierStatus === "pending" ? "verifier pending" :
    verifierStatus === "running" ? "verifier running" :
    verifierStatus === "done" ? "verifier done" :
    "verifier failed";
  return (
    <div data-testid="deluxe-foot" className="deluxe-foot">
      <div className="left">
        <span>4 agent harness</span>
        <span>elapsed <strong>{elapsedSec.toFixed(1)}s</strong></span>
        <span>tool calls {toolCallCount}</span>
        <span>{verifierState}</span>
      </div>
      <div className="upstage">위탁 고지 · Upstage AI 송신 중</div>
    </div>
  );
}
```

`elapsedSec` 계산: ComparingDeluxe 안에서 `useEffect` + `setInterval` 으로 매 초 갱신, 또는 props 로 받기. 단순화를 위해 ComparingDeluxe 내부 state 로 `elapsedSec` 관리 (Date.now() - first cell.agents.a.started_at 또는 first agent started_at).

```tsx
const [elapsedSec, setElapsedSec] = useState(0);
useEffect(() => {
  const earliestStart = cells[0]?.agents.a.started_at ?? null;
  if (earliestStart === null) return;
  const tick = () => setElapsedSec((Date.now() - earliestStart) / 1000);
  tick();
  const t = setInterval(tick, 1000);
  return () => clearInterval(t);
}, [cells[0]?.agents.a.started_at]);
```

- [ ] **Step 3: ComparingDeluxe.test.tsx 갱신**

기존 5 케이스 유지 + props 시그니처 변경 반영 + deluxe-foot 의 tool calls / verifier state 검증:
```tsx
test("DeluxeFoot 의 tool calls 가 subtask label 안 'tool' 포함 행 수", () => {
  const cells = [cellWith((a) => ({
    ...a,
    b: { ...a.b, subtasks: [{ id: "s1", label: "tool · search_case_law", status: "done", duration_ms: 1000 }] },
  }))];
  render(<ComparingDeluxe cells={cells} activeIndex={0} isCatchUpPending={false} />);
  expect(screen.getByText(/tool calls 1/)).toBeInTheDocument();
});

test("DeluxeFoot 의 verifier state 가 pending/running/done 반영", () => {
  const cells = [cellWith((a) => ({ ...a, verifier: { ...a.verifier, status: "running" } }))];
  render(<ComparingDeluxe cells={cells} activeIndex={0} isCatchUpPending={false} />);
  expect(screen.getByText(/verifier running/)).toBeInTheDocument();
});
```

기존 "DeluxeFoot — agent 수 / elapsed / upstage 위탁 고지" 케이스 텍스트 검증 갱신.

- [ ] **Step 4: PASS + Commit**

```bash
git add frontend/src/features/analyze/ComparingDeluxe.tsx \
  frontend/src/features/analyze/__tests__/ComparingDeluxe.test.tsx \
  frontend/src/globals.css
git commit -m "feat(analyze): DeluxeFoot v2 + ComparingDeluxe layout per mockup v3"
```

---

### Task B1: backend pipeline.py comparing stage cell-level emit

**Files:**
- Modify: `backend/src/app/services/pipeline.py`
- Modify: `backend/tests/services/test_pipeline.py`

- [ ] **Step 1: pipeline.py 의 comparing 단계 안 cell loop 식별 + emit 추가**

기존 `_emit_retrieve_item_start/_done` (line 166-204) 와 동일 패턴으로 comparing 버전 추가:

```python
async def _emit_compare_item_start(
    session_factory: SessionFactory,
    publisher: SsePublisher,
    job_id: str,
    card: ClassifiedClause,
) -> None:
    new_seq = await _bump_seq(session_factory, job_id)
    await publisher.publish(
        job_id,
        ProgressEvent(
            seq=new_seq,
            stage=JobStage.COMPARING,
            item_id=card.clause.id,
            item_label=card.clause.clause_text[:40],
            item_status="running",
            item_substep=_format_clause_ref(card.clause),
        ),
    )


async def _emit_compare_item_done(
    session_factory: SessionFactory,
    publisher: SsePublisher,
    job_id: str,
    card: ClassifiedClause,
    items_done: int,
    items_total: int,
) -> None:
    new_seq = await _bump_seq(session_factory, job_id)
    await publisher.publish(
        job_id,
        ProgressEvent(
            seq=new_seq,
            stage=JobStage.COMPARING,
            item_id=card.clause.id,
            item_status="done",
            items_done=items_done,
            items_total=items_total,
        ),
    )


def _format_clause_ref(clause) -> str:
    return f"§{clause.clause_order}"
```

호출 위치: `_analyze_with_stage_events` 또는 comparing loop 내부 각 cell 처리 직전/직후. 기존 retrieving loop pattern 그대로 이식.

- [ ] **Step 2: test_pipeline.py 에 comparing item_id emit 검증 케이스 추가**

```python
async def test_comparing_stage_emits_per_cell_progress_event(...):
    # given: 2 cells
    # when: pipeline 실행
    # then: comparing stage 의 ProgressEvent 4건 (start/done x 2 cells), 각각 item_id/item_label/item_substep 채워짐
    progress_events = [e for e in captured if isinstance(e, ProgressEvent) and e.stage == JobStage.COMPARING]
    starts = [e for e in progress_events if e.item_status == "running"]
    dones = [e for e in progress_events if e.item_status == "done"]
    assert len(starts) == 2
    assert len(dones) == 2
    assert all(e.item_id is not None for e in starts)
    assert all(e.item_label is not None for e in starts)
    assert all(e.item_substep is not None for e in starts)
```

기존 pipeline test fixture 가 multiagent + 일반 모드 둘 다 있을 수 있음. multiagent 모드 (`USE_MULTIAGENT=true`) 와 legacy 모드 둘 다 검증 필요할 수 있으나, 본 task 는 일반 `_compare_clause` loop 기준으로 추가. multiagent 의 경우는 별도 확인 후 동일 emit 적용.

- [ ] **Step 3: backend test PASS**

```bash
cd /Users/kwcheon/upstage-hakathon/.claude/worktrees/multiagent-analyze-ui/backend && uv run pytest tests/services/test_pipeline.py -v
```

- [ ] **Step 4: Commit**

```bash
git add backend/src/app/services/pipeline.py backend/tests/services/test_pipeline.py
git commit -m "feat(backend/pipeline): emit cell-level progress events in comparing stage"
```

---

### Task Z1: Acceptance sweep — visual smoke + grep 갱신 + 전체 회귀

**Files:**
- None new. 기존 visual + 자동 검증.

- [ ] **Step 1: 폰트 grep (보정된 패턴)**

```bash
cd /Users/kwcheon/upstage-hakathon/.claude/worktrees/multiagent-analyze-ui && \
  grep -rn "IBM[+ ]Plex[+ ]Mono\|JetBrains[+ ]Mono\|Noto[+ ]Serif[+ ]KR" frontend/src/ frontend/index.html 2>&1
```
Expected: 0 hits.

- [ ] **Step 2: 전체 자동 검증**

```bash
cd /Users/kwcheon/upstage-hakathon/.claude/worktrees/multiagent-analyze-ui/frontend && pnpm test --run && pnpm typecheck && pnpm lint && pnpm build
cd /Users/kwcheon/upstage-hakathon/.claude/worktrees/multiagent-analyze-ui/backend && uv run pytest -q
```

- [ ] **Step 3: visual smoke (수동)**

`pnpm dev` 으로 dev server 띄우고 브라우저에서 분석 진행. 다음 항목 확인:
- (1) page-head 의 eyebrow + liveblip + h1 + 우측 cancel btn 정합
- (2) stage-rail 의 head row + horizontal 6 dot + connector line + active 시 ipulse
- (3) comparing 진입 후 deluxe panel 의 topology head + svg agent icons + halo r1/r2 (running 시) + check-bg badge (done 시) + role text elapsed
- (4) cell-bar 의 title + small clause_ref subtitle
- (5) AgentBubble 의 avatar halo + agent SVG icon + bubble-head ts + subtrail (running 시 spinner+label, done 시 check+ms)
- (6) Verifier 의 running subtask 에 current/total 표기 (event 도착 시)
- (7) DeluxeFoot 의 left inline + tool calls N + verifier state + 우측 위탁 고지
- (8) Pretendard 단일 폰트 (모든 텍스트 일관성)

- [ ] **Step 4: Commit (acceptance sweep marker)**

```bash
git commit --allow-empty -m "test(analyze): mockup-fidelity acceptance sweep — 12/12 PASS"
```

---

## Self-Review checklist

- [x] **Spec coverage**: §2 (page-head F4), §3 (stage-rail F3), §4 (Topology F6), §5 (CellPager F7), §6 (AgentBubble F8 + AgentIcon F5), §7 (DeluxeFoot F9), §8 (IBM Plex Mono F1), §9 (backend B1), §10 (acceptance Z1)
- [x] **U-5 폐기**: F2 가 `agent_subtask_progress` mapping 부활
- [x] **Type consistency**: AgentId / AgentSlice / CellSlice / Subtask 그대로 유지. Subtask.current/total 활성화
- [x] **Backwards compat**: 기존 data-testid 보존 (stage-row-*, prep-chip, stage-cancel-button, cell-pager, agent-bubble-*, topology-node-*, topology-edge-*, comparing-deluxe, deluxe-foot, deluxe-reconnecting). 신규 추가: page-head, cell-bar, agent-icon-*
- [x] **No placeholders**: 모든 task 에 실제 코드 / 명령 / 테스트
- [x] **Frontend / backend 분리**: F* = frontend, B* = backend, Z = closing

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-05-14-multiagent-analyze-ui-mockup-fidelity.md`.

Execution: subagent-driven-development.
실행 순서 권장: **F1 → F2 → F3 → F4 → F5 → F6 → F7 → F8 → F9 → B1 → Z1**. F1/F2 가 다른 모든 task 의 의존 (CSS keyframes + Subtask 활성화). F3/F4 가 layout 의 기반. F5 는 F6/F8 의 의존. F6 → F7 → F8 → F9 가 layout 순서. B1 은 frontend 와 독립이지만 deluxe panel 본체를 시각 확인하려면 B1 이 머지된 후 visual smoke 가능. Z1 마지막.
