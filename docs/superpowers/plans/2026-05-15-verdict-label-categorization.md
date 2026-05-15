# Verdict 라벨 카테고리 분리 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** comparing 단계 완료 셀 라벨을 단일화하고("검토 완료"), 외부 오류(agent 단위 실패) 한 종류만 회색 톤 "검토 실패" 로 분리한다.

**Architecture:** `frontend/src/features/analyze/comparingView.ts` 의 `doneCellVerdictLabel` 한 함수를 outcome 분기와 표시 라벨 두 함수로 분리. `ComparingDetail.tsx:DoneRow` 가 outcome 기반으로 배지 클래스를 가른다. backend 변경 없음 — `agent_done.status === "failed"` 신호는 이미 frontend 슬라이스(`agents[id].status === "failed"`)에 들어와 있다.

**Tech Stack:** TypeScript, React, Vitest, Tailwind 토큰 (`text-risk-green`/`bg-riskBg-green` 유지, 신규 회색 = `text-ink-500`/`bg-ink-100`/`border-ink-300/40`).

**Spec:** `docs/superpowers/specs/2026-05-15-verdict-label-categorization-design.md`

**Working directory:** `/Users/kwcheon/upstage-hakathon/.claude/worktrees/analyze-page-redesign` (모든 셸 명령은 이 워크트리 루트 기준. `cd frontend && pnpm <cmd>` 패턴 사용).

---

## Task 1: comparingView.ts — outcome / label 두 함수 추가 (TDD)

기존 `doneCellVerdictLabel` 함수는 Task 2 에서 제거. Task 1 에서는 새 함수만 추가하고 테스트로 동작을 고정한다.

**Files:**
- Modify: `frontend/src/features/analyze/comparingView.ts`
- Modify: `frontend/src/features/analyze/__tests__/comparingView.test.ts`

---

- [ ] **Step 1: comparingView.test.ts 의 `doneCellVerdictLabel` describe 블록 전체 교체**

`frontend/src/features/analyze/__tests__/comparingView.test.ts` 의 51-76 라인 (`describe("doneCellVerdictLabel", ...)`) 를 아래 코드로 교체.

상단 import 도 같이 갱신:
```ts
import { splitCells, readableAgentText, doneCellOutcome, doneCellLabel } from "../comparingView";
import type { AgentSlice } from "../agentState";
```

`describe` 본문:
```ts
function agent(over: Partial<AgentSlice>): AgentSlice {
  return { status: "pending", subtasks: [], ...over };
}

describe("doneCellOutcome", () => {
  test("agents 전부 ok 종결이면 completed", () => {
    const c = cell({
      status: "done",
      agents: {
        a: agent({ status: "done" }),
        b: agent({ status: "done" }),
        judge: agent({ status: "done" }),
        verifier: agent({ status: "done" }),
      },
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }],
    });
    expect(doneCellOutcome(c)).toBe("completed");
  });

  test("verifier verdict 가 fail 이어도 agents 가 failed 아니면 completed (가드 흡수)", () => {
    const c = cell({
      status: "done",
      agents: {
        a: agent({ status: "done" }),
        b: agent({ status: "done" }),
        judge: agent({ status: "done" }),
        verifier: agent({ status: "done" }),
      },
      loop_turns: [
        { role: "verify", agent_id: "verifier", verdict: "fail", flags: ["판례 인용 부재"] },
      ],
    });
    expect(doneCellOutcome(c)).toBe("completed");
  });

  test("agents.a.status === 'failed' 면 failed", () => {
    const c = cell({
      status: "done",
      agents: {
        a: agent({ status: "failed" }),
        b: agent({ status: "done" }),
        judge: agent({ status: "pending" }),
        verifier: agent({ status: "pending" }),
      },
    });
    expect(doneCellOutcome(c)).toBe("failed");
  });

  test("agents.verifier.status === 'failed' 면 failed", () => {
    const c = cell({
      status: "done",
      agents: {
        a: agent({ status: "done" }),
        b: agent({ status: "done" }),
        judge: agent({ status: "done" }),
        verifier: agent({ status: "failed" }),
      },
    });
    expect(doneCellOutcome(c)).toBe("failed");
  });
});

describe("doneCellLabel", () => {
  test("completed → '검토 완료'", () => {
    expect(doneCellLabel("completed")).toBe("검토 완료");
  });
  test("failed → '검토 실패'", () => {
    expect(doneCellLabel("failed")).toBe("검토 실패");
  });
});
```

---

- [ ] **Step 2: 테스트 실패 확인**

Run:
```
cd frontend && pnpm test src/features/analyze/__tests__/comparingView.test.ts
```

Expected: FAIL — `doneCellOutcome` / `doneCellLabel` 가 `../comparingView` 에서 export 되지 않음(타입/런타임 에러).

---

- [ ] **Step 3: comparingView.ts 에 두 함수 추가**

`frontend/src/features/analyze/comparingView.ts` 마지막 export 직전(`export { AGENT_ORDER };` 위)에 다음을 추가. 기존 `doneCellVerdictLabel` 은 일단 그대로 둔다 (Task 2 에서 제거).

```ts
export type DoneCellOutcome = "completed" | "failed";

/** 완료 셀의 분기 outcome — agent 단위 실패가 하나라도 있으면 failed, 아니면 completed */
export function doneCellOutcome(cell: CellSlice): DoneCellOutcome {
  const anyFailed = AGENT_ORDER.some((id) => cell.agents[id].status === "failed");
  return anyFailed ? "failed" : "completed";
}

/** outcome 에 대응하는 사용자 표시 라벨 */
export function doneCellLabel(outcome: DoneCellOutcome): string {
  return outcome === "failed" ? "검토 실패" : "검토 완료";
}
```

---

- [ ] **Step 4: 테스트 통과 확인**

Run:
```
cd frontend && pnpm test src/features/analyze/__tests__/comparingView.test.ts
```

Expected: PASS — `doneCellOutcome` 6개 + `doneCellLabel` 2개 + 기존 `splitCells` / `readableAgentText` 케이스 모두 통과.

---

- [ ] **Step 5: 커밋**

```
git add frontend/src/features/analyze/comparingView.ts frontend/src/features/analyze/__tests__/comparingView.test.ts
git commit -m "feat(analyze): doneCellOutcome / doneCellLabel 두 함수 추가"
```

---

## Task 2: ComparingDetail DoneRow 재배선 + legacy 함수 제거

DoneRow 가 outcome 기반으로 배지 클래스 가르도록 재배선하고, 더 이상 참조되지 않는 `doneCellVerdictLabel` 을 comparingView.ts 에서 제거한다.

**Files:**
- Modify: `frontend/src/features/analyze/__tests__/ComparingDetail.test.tsx`
- Modify: `frontend/src/features/analyze/stages/ComparingDetail.tsx`
- Modify: `frontend/src/features/analyze/comparingView.ts`

---

- [ ] **Step 1: ComparingDetail.test.tsx 갱신**

`frontend/src/features/analyze/__tests__/ComparingDetail.test.tsx` 의 두 테스트를 새 라벨/픽스처에 맞게 교체한다.

(a) 46-53 라인 "완료 조항은 판정 배지와 함께" 테스트를 아래로 교체:
```tsx
  test("완료 조항은 '검토 완료' 라벨로 표시", () => {
    const done = cell({
      cell_id: "d", title: "제7조", status: "done", rewrite_attempts: 1,
      agents: {
        a: { status: "done", subtasks: [] },
        b: { status: "done", subtasks: [] },
        judge: { status: "done", subtasks: [] },
        verifier: { status: "done", subtasks: [] },
      },
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }],
    });
    const text = render(<ComparingDetail cells={[done]} itemsDone={1} itemsTotal={1} />)
      .container.textContent ?? "";
    expect(text).toContain("제7조");
    expect(text).toContain("검토 완료");
    expect(text).not.toContain("재작성");
  });
```

(b) 75-90 라인 "검토 실패 완료 조항은 '검토 실패' 빨강 배지" 테스트를 아래 두 케이스로 교체:
```tsx
  test("agent 단위 실패가 있는 완료 조항은 '검토 실패' 회색 배지", () => {
    const failedCell = cell({
      cell_id: "f", title: "제9조", status: "done",
      agents: {
        a: { status: "failed", subtasks: [] },
        b: { status: "done", subtasks: [] },
        judge: { status: "pending", subtasks: [] },
        verifier: { status: "pending", subtasks: [] },
      },
    });
    const { container } = render(
      <ComparingDetail cells={[failedCell]} itemsDone={1} itemsTotal={1} />,
    );
    expect(container.textContent ?? "").toContain("검토 실패");
    const badge = Array.from(container.querySelectorAll("span")).find(
      (el) => el.textContent === "검토 실패",
    );
    expect(badge?.className).toContain("text-ink-500");
    expect(badge?.className).not.toContain("text-risk-red");
  });

  test("verifier verdict=fail 이지만 agents 가 다 ok 인 셀은 '검토 완료' 초록 배지 (가드 흡수)", () => {
    const guardedCell = cell({
      cell_id: "g", title: "제10조", status: "done",
      agents: {
        a: { status: "done", subtasks: [] },
        b: { status: "done", subtasks: [] },
        judge: { status: "done", subtasks: [] },
        verifier: { status: "done", subtasks: [] },
      },
      loop_turns: [
        { role: "verify", agent_id: "verifier", verdict: "fail", flags: ["판례 인용 부재"] },
      ],
    });
    const { container } = render(
      <ComparingDetail cells={[guardedCell]} itemsDone={1} itemsTotal={1} />,
    );
    const badge = Array.from(container.querySelectorAll("span")).find(
      (el) => el.textContent === "검토 완료",
    );
    expect(badge?.className).toContain("text-risk-green");
  });
```

---

- [ ] **Step 2: 테스트 실패 확인**

Run:
```
cd frontend && pnpm test src/features/analyze/__tests__/ComparingDetail.test.tsx
```

Expected: FAIL — 새 케이스가 기존 `doneCellVerdictLabel` 분기로는 "검토 완료" 를 만들지 못함. "agent 단위 실패" 케이스도 회색 클래스 단언이 빨간 분기로 떨어져 실패.

---

- [ ] **Step 3: ComparingDetail.tsx DoneRow 재배선**

`frontend/src/features/analyze/stages/ComparingDetail.tsx` 의 3, 19-36 라인을 갱신.

import 교체:
```ts
import { doneCellLabel, doneCellOutcome, splitCells } from "../comparingView";
```

`DoneRow` 와 그 위의 배지 클래스 상수를 다음으로 교체:
```tsx
const COMPLETED_BADGE =
  "al-badgepop text-[9.5px] font-bold text-risk-green bg-riskBg-green border border-emerald-100 rounded-sm px-2 py-0.5";

const FAILED_BADGE =
  "al-badgepop text-[9.5px] font-bold text-ink-500 bg-ink-100 border border-ink-300/40 rounded-sm px-2 py-0.5";

function DoneRow({ cell }: { cell: CellSlice }) {
  const outcome = doneCellOutcome(cell);
  const label = doneCellLabel(outcome);
  return (
    <div className="flex items-center justify-between text-[11.5px] py-1.5 border-b border-ink-200/60 text-ink-700">
      <span>{cell.title}</span>
      <span className={outcome === "failed" ? FAILED_BADGE : COMPLETED_BADGE}>{label}</span>
    </div>
  );
}
```

---

- [ ] **Step 4: 테스트 통과 확인**

Run:
```
cd frontend && pnpm test src/features/analyze/__tests__/ComparingDetail.test.tsx
```

Expected: PASS — 갱신된 두 케이스 + 신규 케이스 + 기존 케이스(섹션 분리, 4개 초과 접기) 모두 통과.

---

- [ ] **Step 5: 기존 `doneCellVerdictLabel` 제거**

`frontend/src/features/analyze/comparingView.ts` 의 40-47 라인 (`/** 완료 조항의 판정 라벨 */ export function doneCellVerdictLabel ...`) 함수를 통째로 삭제한다.

해당 파일의 다른 부분과 다른 파일들은 이 함수를 더 이상 import 하지 않는다 (Task 2 Step 1, Step 3 에서 이미 새 함수로 전환됨, comparingView.test.ts 도 Task 1 Step 1 에서 import 갱신됨).

---

- [ ] **Step 6: 전체 게이트**

Run:
```
cd frontend && pnpm test
cd frontend && pnpm lint
cd frontend && pnpm typecheck
```

Expected: 세 명령 모두 그린. 어디서도 `doneCellVerdictLabel` 참조 안 남음.

---

- [ ] **Step 7: 커밋**

```
git add frontend/src/features/analyze/comparingView.ts frontend/src/features/analyze/stages/ComparingDetail.tsx frontend/src/features/analyze/__tests__/ComparingDetail.test.tsx
git commit -m "feat(analyze): ComparingDetail DoneRow 를 outcome 기반으로 재배선 + legacy doneCellVerdictLabel 제거"
```
