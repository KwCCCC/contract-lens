# 분석 페이지 리디자인 — Agentic Loop 가시화 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 분석 페이지를 고정 슬롯 컨베이어 + 마스터-디테일 구조로 재설계하고, 백엔드의 행동·판단·검증·개선 agentic loop을 SSE로 노출해 화면에 가시화한다.

**Architecture:** 백엔드는 SSE 이벤트 2종(verdict, rewrite)만 추가하고 orchestrator의 기존 rewrite loop에서 emit한다. 프론트는 신규 이벤트를 SSE 수신 계층에 반영하고, `features/analyze/`를 `StageConveyor` + 단계별 슬롯 컴포넌트로 재구성한다. 대조 단계 슬롯은 안정된 조항 리스트(마스터)와 loop 대화 피드(디테일)로 나뉜다.

**Tech Stack:** 백엔드 FastAPI / Pydantic / pytest. 프론트 React + TypeScript + Vite + vitest + @testing-library/react. SSE 스키마는 `backend/sse_schema.json`에서 `events.ts`/`events.zod.ts`로 생성됨.

**Spec:** `docs/superpowers/specs/2026-05-15-analyze-page-redesign-design.md`

---

## File Structure

**백엔드 (수정)**
- `backend/src/app/sse/events.py` — `AgentVerdictEvent`, `AgentRewriteEvent` 추가 + `SseEvent` union.
- `backend/src/app/services/multiagent/sse.py` — `MultiAgentBroadcaster.agent_verdict`, `agent_rewrite_started`.
- `backend/src/app/services/multiagent/orchestrator.py` — rewrite loop에서 verdict/rewrite emit + 재작성된 judge message emit.
- `backend/sse_schema.json`, `frontend/src/api/events.ts`, `frontend/src/api/events.zod.ts` — 재생성.

**프론트 SSE 수신 (수정)**
- `frontend/src/features/analyze/sseMapper.ts` — 신규 이벤트 → `AnalyzeEvent`.
- `frontend/src/features/analyze/agentState.ts` — `LoopTurn` 타입, `CellSlice` 필드 추가, `applyAgentVerdict`/`applyAgentRewrite`, `applyAgentMessage` 확장.
- `frontend/src/features/analyze/state.ts` — `AnalyzeEvent`에 `AGENT_VERDICT`/`AGENT_REWRITE` + reducer.

**프론트 i18n / CSS (수정·생성)**
- `frontend/src/i18n/stage-labels.ts` — 표시 단계 라벨·매핑.
- `frontend/src/i18n/agent-labels.ts` (생성) — 에이전트 표시명·loop 역할 라벨.
- `frontend/src/globals.css` — conveyor·slot·master-detail·loop-tag 스타일.

**프론트 컴포넌트 (생성)**
- `frontend/src/features/analyze/LoopTopology.tsx` — 4노드 그래프 + 개선 엣지.
- `frontend/src/features/analyze/LoopConversation.tsx` — loop 대화 피드.
- `frontend/src/features/analyze/ClauseList.tsx` — 안정 조항 리스트(마스터).
- `frontend/src/features/analyze/ClauseLoopDetail.tsx` — 선택 조항 디테일.
- `frontend/src/features/analyze/StageConveyor.tsx` — 컨베이어 레일.
- `frontend/src/features/analyze/slots/ComparingSlot.tsx` — 마스터-디테일 컨테이너.
- `frontend/src/features/analyze/slots/DocumentReadingSlot.tsx`
- `frontend/src/features/analyze/slots/ExtractionSlot.tsx`
- `frontend/src/features/analyze/slots/EvidenceMatchingSlot.tsx`
- `frontend/src/features/analyze/slots/ReportAssemblySlot.tsx`

**프론트 컴포넌트 (수정·삭제)**
- `frontend/src/features/analyze/AnalyzePage.tsx` — 본문을 `StageConveyor`로 교체.
- 삭제: `CellPager.tsx`, `StageProgress.tsx`, `ComparingDeluxe.tsx`, `AgentBubble.tsx`, `Topology.tsx`, `DeluxeReconnectingPlaceholder.tsx` 및 각 `__tests__`.

---

## Phase 1 — 백엔드: agentic loop SSE 이벤트

### Task 1: SSE 이벤트 클래스 — AgentVerdictEvent / AgentRewriteEvent

**Files:**
- Modify: `backend/src/app/sse/events.py`
- Test: `backend/tests/sse/test_agent_loop_events.py`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/sse/test_agent_loop_events.py`:

```python
from app.sse.events import AgentRewriteEvent, AgentVerdictEvent


def test_agent_verdict_event_shape() -> None:
    ev = AgentVerdictEvent(seq=3, cell_id="c1", verdict="rewrite", flags=["단정 표현"])
    assert ev.type == "agent_verdict"
    assert ev.verdict == "rewrite"
    assert ev.flags == ["단정 표현"]


def test_agent_rewrite_event_shape() -> None:
    ev = AgentRewriteEvent(seq=4, cell_id="c1", attempt=1)
    assert ev.type == "agent_rewrite"
    assert ev.attempt == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/sse/test_agent_loop_events.py -v`
Expected: FAIL — `ImportError: cannot import name 'AgentVerdictEvent'`

- [ ] **Step 3: Add the event classes**

In `backend/src/app/sse/events.py`, after `AgentDoneEvent` (around line 129), add:

```python
class AgentVerdictEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent_verdict"] = "agent_verdict"
    seq: int
    cell_id: str
    verdict: Literal["pass", "rewrite", "fail"]
    flags: list[str]


class AgentRewriteEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent_rewrite"] = "agent_rewrite"
    seq: int
    cell_id: str
    attempt: int
```

Then add both to the `SseEvent` union (replace the existing `SseEvent = Annotated[...]` block):

```python
SseEvent = Annotated[
    StageEvent
    | ProgressEvent
    | DoneEvent
    | ErrorEvent
    | CancelledEvent
    | AgentStartedEvent
    | AgentSubtaskStartedEvent
    | AgentSubtaskProgressEvent
    | AgentSubtaskDoneEvent
    | AgentMessageEvent
    | AgentDoneEvent
    | AgentVerdictEvent
    | AgentRewriteEvent,
    Field(discriminator="type"),
]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && uv run pytest tests/sse/test_agent_loop_events.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/app/sse/events.py backend/tests/sse/test_agent_loop_events.py
git commit -m "feat(sse): AgentVerdictEvent / AgentRewriteEvent 이벤트 추가"
```

---

### Task 2: Broadcaster 메서드 — agent_verdict / agent_rewrite_started

**Files:**
- Modify: `backend/src/app/services/multiagent/sse.py`
- Test: `backend/tests/services/multiagent/test_sse.py`

- [ ] **Step 1: Write the failing test**

Append to `backend/tests/services/multiagent/test_sse.py`:

```python
@pytest.mark.asyncio
async def test_broadcaster_emits_agent_verdict() -> None:
    pub = _FakePublisher()
    bc = MultiAgentBroadcaster(publisher=pub, job_id="job_1", seq_factory=_async_seq(4))
    await bc.agent_verdict(cell_id="c1", verdict="rewrite", flags=["단정 표현"])
    ev = pub.events[0][1]
    assert ev.type == "agent_verdict"
    assert ev.seq == 5
    assert ev.verdict == "rewrite"
    assert ev.flags == ["단정 표현"]


@pytest.mark.asyncio
async def test_broadcaster_emits_agent_rewrite() -> None:
    pub = _FakePublisher()
    bc = MultiAgentBroadcaster(publisher=pub, job_id="job_1", seq_factory=_async_seq(7))
    await bc.agent_rewrite_started(cell_id="c1", attempt=2)
    ev = pub.events[0][1]
    assert ev.type == "agent_rewrite"
    assert ev.seq == 8
    assert ev.attempt == 2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/services/multiagent/test_sse.py -v -k "verdict or rewrite"`
Expected: FAIL — `AttributeError: 'MultiAgentBroadcaster' object has no attribute 'agent_verdict'`

- [ ] **Step 3: Add the broadcaster methods**

In `backend/src/app/services/multiagent/sse.py`, update the import block to include the new events:

```python
from app.sse.events import (
    AgentDoneEvent,
    AgentMessageEvent,
    AgentRewriteEvent,
    AgentStartedEvent,
    AgentSubtaskDoneEvent,
    AgentSubtaskProgressEvent,
    AgentSubtaskStartedEvent,
    AgentVerdictEvent,
)
```

Then add two methods to `MultiAgentBroadcaster`, after `agent_done`:

```python
    async def agent_verdict(self, *, cell_id: str, verdict: Literal["pass", "rewrite", "fail"], flags: list[str]) -> None:
        await self._pub.publish(self._job_id, AgentVerdictEvent(
            seq=await self._seq(), cell_id=cell_id, verdict=verdict, flags=flags,
        ))

    async def agent_rewrite_started(self, *, cell_id: str, attempt: int) -> None:
        await self._pub.publish(self._job_id, AgentRewriteEvent(
            seq=await self._seq(), cell_id=cell_id, attempt=attempt,
        ))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && uv run pytest tests/services/multiagent/test_sse.py -v`
Expected: PASS (all tests)

- [ ] **Step 5: Commit**

```bash
git add backend/src/app/services/multiagent/sse.py backend/tests/services/multiagent/test_sse.py
git commit -m "feat(multiagent): broadcaster 에 agent_verdict / agent_rewrite_started 추가"
```

---

### Task 3: Orchestrator emit + 스키마 재생성

**Files:**
- Modify: `backend/src/app/services/multiagent/orchestrator.py:50-71`
- Test: `backend/tests/services/multiagent/test_orchestrator.py`
- Regenerate: `backend/sse_schema.json`, `frontend/src/api/events.ts`, `frontend/src/api/events.zod.ts`

- [ ] **Step 1: Write the failing test**

Read `backend/tests/services/multiagent/test_orchestrator.py` first to reuse its fixtures (fake `llm_call`, fake broadcaster). Append a test that drives a `rewrite` verdict once then `pass`, and asserts the broadcaster received `agent_verdict` and `agent_rewrite` events. Use the existing test's broadcaster capture pattern. Concretely:

```python
@pytest.mark.asyncio
async def test_compare_cell_emits_verdict_and_rewrite_events() -> None:
    # Arrange: llm_call scripted so verifier returns verdict="rewrite" once, then "pass".
    # Reuse the module's existing _scripted_llm_call / _CapturingBroadcaster helpers;
    # if absent, build a broadcaster whose publish() appends to a list.
    pub = _CapturingBroadcaster()
    cell = {"id": "c1", "clause_text": "...", "dimension_keys": []}
    context = {"standards": [], "stats": [], "precedents": [], "law_index": None, "case_no_set": set(), "chroma": None}
    sem = asyncio.Semaphore(1)

    await compare_cell_multi(
        cell=cell, context=context, broadcaster=pub,
        cell_sem=sem, llm_call=_scripted_llm_call_rewrite_then_pass(),
    )

    types = [e.type for e in pub.published]
    assert "agent_verdict" in types
    assert "agent_rewrite" in types
    # 첫 verdict 는 rewrite, 마지막 verdict 는 pass
    verdicts = [e.verdict for e in pub.published if e.type == "agent_verdict"]
    assert verdicts[0] == "rewrite"
    assert verdicts[-1] == "pass"
```

If `test_orchestrator.py` has no reusable scripted-llm helper, add a minimal `_scripted_llm_call_rewrite_then_pass()` that returns terminal-tool calls in order: analyzer_a, analyzer_b, judge, verifier(rewrite), judge(rewrite), verifier(pass). Match the terminal tool names from `agent_a.py`/`agent_b.py`/`agent_judge.py`/`agent_verifier.py` (`submit_analyzer_a`, `submit_analyzer_b`, `submit_judge`, `submit_verifier_verdict`).

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/services/multiagent/test_orchestrator.py -v -k "verdict_and_rewrite"`
Expected: FAIL — assertion error: `"agent_verdict" not in types`

- [ ] **Step 3: Emit verdict / rewrite in orchestrator**

In `backend/src/app/services/multiagent/orchestrator.py`, replace the block from the first `run_agent_verifier` call through the `while` loop (current lines 50-71) with:

```python
            ver_out = await run_agent_verifier(
                cell=cell, judge_out=judge_out, a_out=a_out, b_out=b_out,
                standards_top3=[s.get("document_text", "") for s in context.get("standards", [])],
                case_no_set=context.get("case_no_set", set()),
                broadcaster=broadcaster, cell_id=cell_id, llm_call=llm_call,
            )
            await broadcaster.agent_verdict(
                cell_id=cell_id, verdict=ver_out.verdict, flags=list(ver_out.flags),
            )

            rewrite_attempts = 0
            while ver_out.verdict == "rewrite" and rewrite_attempts < 2:
                rewrite_attempts += 1
                await broadcaster.agent_rewrite_started(
                    cell_id=cell_id, attempt=rewrite_attempts,
                )
                judge_out = await rewrite_judge(
                    judge_out=judge_out, ver_out=ver_out, llm_call=llm_call,
                )
                await broadcaster.agent_message(
                    cell_id=cell_id, agent_id="judge", body=judge_out.model_dump(),
                )
                ver_out = await run_agent_verifier(
                    cell=cell, judge_out=judge_out, a_out=a_out, b_out=b_out,
                    standards_top3=[s.get("document_text", "") for s in context.get("standards", [])],
                    case_no_set=context.get("case_no_set", set()),
                    broadcaster=broadcaster, cell_id=cell_id, llm_call=llm_call,
                )
                await broadcaster.agent_verdict(
                    cell_id=cell_id, verdict=ver_out.verdict, flags=list(ver_out.flags),
                )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && uv run pytest tests/services/multiagent/ -v`
Expected: PASS (all multiagent tests)

- [ ] **Step 5: Regenerate SSE schema + frontend types**

```bash
cd backend && uv run python -m app.prebake.openapi_dump
cd ../frontend && pnpm gen
```

Verify `backend/sse_schema.json` now contains `agent_verdict` / `agent_rewrite`, and `frontend/src/api/events.ts` exports `AgentVerdictEvent` / `AgentRewriteEvent` in the `SseSchema` union.

- [ ] **Step 6: Run typecheck/lint gate**

Run: `cd backend && uv run ruff check . && uv run mypy --strict src`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add backend/src/app/services/multiagent/orchestrator.py backend/tests/services/multiagent/test_orchestrator.py backend/sse_schema.json frontend/src/api/events.ts frontend/src/api/events.zod.ts
git commit -m "feat(multiagent): orchestrator rewrite loop 에서 verdict/rewrite SSE emit + 스키마 재생성"
```

---

## Phase 2 — 프론트: SSE 수신 계층

### Task 4: sseMapper — 신규 이벤트 매핑

**Files:**
- Modify: `frontend/src/features/analyze/sseMapper.ts`
- Test: `frontend/src/features/analyze/__tests__/sseMapper.test.ts`

- [ ] **Step 1: Write the failing test**

Append to `frontend/src/features/analyze/__tests__/sseMapper.test.ts`:

```typescript
  test("agent_verdict event → AGENT_VERDICT", () => {
    const event = {
      type: "agent_verdict",
      seq: 10,
      cell_id: "c-1",
      verdict: "rewrite",
      flags: ["단정 표현"],
    } as unknown as SseEvent;
    expect(mapSseEventToAction(event)).toEqual({
      type: "AGENT_VERDICT",
      cell_id: "c-1",
      verdict: "rewrite",
      flags: ["단정 표현"],
    });
  });

  test("agent_rewrite event → AGENT_REWRITE", () => {
    const event = {
      type: "agent_rewrite",
      seq: 11,
      cell_id: "c-1",
      attempt: 1,
    } as unknown as SseEvent;
    expect(mapSseEventToAction(event)).toEqual({
      type: "AGENT_REWRITE",
      cell_id: "c-1",
      attempt: 1,
    });
  });
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/sseMapper.test.ts`
Expected: FAIL — `mapSseEventToAction` returns `null` for `agent_verdict`

- [ ] **Step 3: Add interfaces, union members, and switch cases**

In `frontend/src/features/analyze/sseMapper.ts`, add two interfaces after `AgentDoneEvent` (around line 58):

```typescript
interface AgentVerdictEvent {
  seq: number;
  type: "agent_verdict";
  cell_id: string;
  verdict: "pass" | "rewrite" | "fail";
  flags: string[];
}
interface AgentRewriteEvent {
  seq: number;
  type: "agent_rewrite";
  cell_id: string;
  attempt: number;
}
```

Add them to the `TaggedSseEvent` union:

```typescript
  | (AgentDoneEvent & { type: "agent_done" })
  | (AgentSubtaskProgressEvent & { type: "agent_subtask_progress" })
  | (AgentVerdictEvent & { type: "agent_verdict" })
  | (AgentRewriteEvent & { type: "agent_rewrite" });
```

Add two cases in the `switch (tagged.type)` of `mapSseEventToAction`, before `default`:

```typescript
    case "agent_verdict":
      return {
        type: "AGENT_VERDICT",
        cell_id: tagged.cell_id,
        verdict: tagged.verdict,
        flags: tagged.flags,
      };
    case "agent_rewrite":
      return {
        type: "AGENT_REWRITE",
        cell_id: tagged.cell_id,
        attempt: tagged.attempt,
      };
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/sseMapper.test.ts`
Expected: PASS

(Note: `AnalyzeEvent` does not yet have `AGENT_VERDICT`/`AGENT_REWRITE` — TypeScript will error. That is fixed in Task 6; if `pnpm test` runs typecheck, expect a type error here and proceed — Task 6 closes it. If the test runner is isolated from typecheck, it passes now.)

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/sseMapper.ts frontend/src/features/analyze/__tests__/sseMapper.test.ts
git commit -m "feat(analyze): sseMapper 에 agent_verdict / agent_rewrite 매핑 추가"
```

---

### Task 5: agentState — LoopTurn 모델 + verdict/rewrite 적용

**Files:**
- Modify: `frontend/src/features/analyze/agentState.ts`
- Test: `frontend/src/features/analyze/__tests__/agentState.test.ts`

- [ ] **Step 1: Write the failing test**

Append to `frontend/src/features/analyze/__tests__/agentState.test.ts`:

```typescript
import {
  applyAgentMessage,
  applyAgentRewrite,
  applyAgentVerdict,
  applyCellStarted,
} from "../agentState";

describe("loop turns", () => {
  const base = applyCellStarted([], {
    cell_id: "c1", cell_index: 0, title: "제1조", clause_ref: "§1",
  });

  test("applyCellStarted seeds loop fields", () => {
    expect(base[0]!.loop_turns).toEqual([]);
    expect(base[0]!.pending_rewrite).toBe(false);
    expect(base[0]!.rewrite_attempts).toBe(0);
  });

  test("agent a message → act turn", () => {
    const next = applyAgentMessage(base, { cell_id: "c1", agent_id: "a", body: { diff: "x" }, ts: 0 });
    expect(next[0]!.loop_turns).toEqual([{ role: "act", agent_id: "a", body: { diff: "x" } }]);
  });

  test("judge message → judge turn; after rewrite → improve turn", () => {
    let s = applyAgentMessage(base, { cell_id: "c1", agent_id: "judge", body: { summary: "초안" }, ts: 0 });
    expect(s[0]!.loop_turns.at(-1)).toEqual({ role: "judge", agent_id: "judge", body: { summary: "초안" } });
    s = applyAgentRewrite(s, { cell_id: "c1", attempt: 1 });
    expect(s[0]!.pending_rewrite).toBe(true);
    expect(s[0]!.rewrite_attempts).toBe(1);
    s = applyAgentMessage(s, { cell_id: "c1", agent_id: "judge", body: { summary: "재작성" }, ts: 0 });
    expect(s[0]!.loop_turns.at(-1)).toEqual({ role: "improve", agent_id: "judge", body: { summary: "재작성" } });
    expect(s[0]!.pending_rewrite).toBe(false);
  });

  test("verdict → verify turn; verifier message does not add a turn", () => {
    let s = applyAgentMessage(base, { cell_id: "c1", agent_id: "verifier", body: { verdict: "pass" }, ts: 0 });
    expect(s[0]!.loop_turns).toEqual([]);
    s = applyAgentVerdict(s, { cell_id: "c1", verdict: "pass", flags: [] });
    expect(s[0]!.loop_turns.at(-1)).toEqual({ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/agentState.test.ts`
Expected: FAIL — `applyAgentVerdict` not exported / `loop_turns` undefined

- [ ] **Step 3: Extend agentState**

In `frontend/src/features/analyze/agentState.ts`:

Add types after `AgentId` (line 1):

```typescript
export type LoopRole = "act" | "judge" | "verify" | "improve";

export interface LoopTurn {
  role: LoopRole;
  agent_id: AgentId;
  body?: Record<string, unknown>;
  verdict?: "pass" | "rewrite" | "fail";
  flags?: string[];
}
```

Extend `CellSlice` (add three fields):

```typescript
export interface CellSlice {
  cell_id: string;
  cell_index: number;
  title: string;
  clause_ref: string;
  status: "pending" | "running" | "done";
  agents: Record<AgentId, AgentSlice>;
  loop_turns: LoopTurn[];
  pending_rewrite: boolean;
  rewrite_attempts: number;
}
```

In `applyCellStarted`, seed the new fields in the pushed object:

```typescript
  return [
    ...cells,
    {
      cell_id: e.cell_id,
      cell_index: e.cell_index,
      title: e.title,
      clause_ref: e.clause_ref,
      status: "running",
      agents: emptyAgentSlice(),
      loop_turns: [],
      pending_rewrite: false,
      rewrite_attempts: 0,
    },
  ];
```

Replace `applyAgentMessage` with:

```typescript
export function applyAgentMessage(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; body: Record<string, unknown>; ts: number },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) => {
    const withAgent = updateAgent(c, e.agent_id, (a) => ({ ...a, message: e.body }));
    if (e.agent_id === "verifier") return withAgent;
    const role: LoopRole =
      e.agent_id === "judge" ? (c.pending_rewrite ? "improve" : "judge") : "act";
    return {
      ...withAgent,
      loop_turns: [...withAgent.loop_turns, { role, agent_id: e.agent_id, body: e.body }],
      pending_rewrite: e.agent_id === "judge" ? false : c.pending_rewrite,
    };
  });
}
```

Add two new functions at the end of the file:

```typescript
export function applyAgentVerdict(
  cells: CellSlice[],
  e: { cell_id: string; verdict: "pass" | "rewrite" | "fail"; flags: string[] },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) => ({
    ...c,
    loop_turns: [
      ...c.loop_turns,
      { role: "verify", agent_id: "verifier", verdict: e.verdict, flags: e.flags },
    ],
  }));
}

export function applyAgentRewrite(
  cells: CellSlice[],
  e: { cell_id: string; attempt: number },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) => ({
    ...c,
    pending_rewrite: true,
    rewrite_attempts: e.attempt,
  }));
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/agentState.test.ts`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/agentState.ts frontend/src/features/analyze/__tests__/agentState.test.ts
git commit -m "feat(analyze): agentState 에 LoopTurn 모델 + verdict/rewrite 적용 함수"
```

---

### Task 6: state.ts — AnalyzeEvent + reducer

**Files:**
- Modify: `frontend/src/features/analyze/state.ts`
- Test: `frontend/src/features/analyze/__tests__/reducer.test.ts`

- [ ] **Step 1: Write the failing test**

Append to `frontend/src/features/analyze/__tests__/reducer.test.ts` (reuse existing helpers for building a `streaming` state with a cell; if none, build it by dispatching `TIER2_ACCEPTED` then `SSE_STAGE` to `comparing` then `CELL_STARTED`):

```typescript
test("AGENT_VERDICT appends a verify turn to the cell", () => {
  let s = analyzeReducer(initialState, { type: "SUBMIT", file: new File([], "x"), consent: true });
  s = analyzeReducer(s, { type: "TIER2_ACCEPTED", jobId: "j1", fileName: "x" });
  s = analyzeReducer(s, { type: "SSE_STAGE", stage: "comparing", stageLabel: "대조", now: 0 });
  s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "제1조", clause_ref: "§1" });
  s = analyzeReducer(s, { type: "AGENT_VERDICT", cell_id: "c1", verdict: "pass", flags: [] });
  if (s.status !== "streaming") throw new Error("expected streaming");
  expect(s.cells[0]!.loop_turns.at(-1)).toEqual({
    role: "verify", agent_id: "verifier", verdict: "pass", flags: [],
  });
});

test("AGENT_REWRITE sets pending_rewrite", () => {
  let s = analyzeReducer(initialState, { type: "SUBMIT", file: new File([], "x"), consent: true });
  s = analyzeReducer(s, { type: "TIER2_ACCEPTED", jobId: "j1", fileName: "x" });
  s = analyzeReducer(s, { type: "SSE_STAGE", stage: "comparing", stageLabel: "대조", now: 0 });
  s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "제1조", clause_ref: "§1" });
  s = analyzeReducer(s, { type: "AGENT_REWRITE", cell_id: "c1", attempt: 1 });
  if (s.status !== "streaming") throw new Error("expected streaming");
  expect(s.cells[0]!.pending_rewrite).toBe(true);
  expect(s.cells[0]!.rewrite_attempts).toBe(1);
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/reducer.test.ts`
Expected: FAIL — `AGENT_VERDICT` not assignable to `AnalyzeEvent`

- [ ] **Step 3: Extend AnalyzeEvent and reducer**

In `frontend/src/features/analyze/state.ts`:

Add to the imports from `./agentState`:

```typescript
import {
  applyAgentDone,
  applyAgentMessage,
  applyAgentRewrite,
  applyAgentStarted,
  applyAgentSubtaskDone,
  applyAgentSubtaskProgress,
  applyAgentSubtaskStarted,
  applyAgentVerdict,
  applyCellDone,
  applyCellStarted,
  type AgentId,
  type CellSlice,
} from "./agentState";
```

Add to the `AnalyzeEvent` union (after `AGENT_DONE`):

```typescript
  | { type: "AGENT_VERDICT"; cell_id: string; verdict: "pass" | "rewrite" | "fail"; flags: string[] }
  | { type: "AGENT_REWRITE"; cell_id: string; attempt: number }
```

In the reducer, add handling in **both** the `"streaming"` case and the `"cancel_requested"` case, alongside the existing `AGENT_*` handlers:

```typescript
      if (event.type === "AGENT_VERDICT") {
        return { ...state, cells: applyAgentVerdict(state.cells, event) };
      }
      if (event.type === "AGENT_REWRITE") {
        return { ...state, cells: applyAgentRewrite(state.cells, event) };
      }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/reducer.test.ts src/features/analyze/__tests__/sseMapper.test.ts`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/state.ts frontend/src/features/analyze/__tests__/reducer.test.ts
git commit -m "feat(analyze): reducer 에 AGENT_VERDICT / AGENT_REWRITE 처리"
```

---

## Phase 3 — 프론트: i18n + CSS

### Task 7: i18n — 표시 단계 라벨 + 에이전트/loop 역할 라벨

**Files:**
- Modify: `frontend/src/i18n/stage-labels.ts`
- Create: `frontend/src/i18n/agent-labels.ts`
- Test: `frontend/src/i18n/__tests__/labels.test.ts`

- [ ] **Step 1: Write the failing test**

Create `frontend/src/i18n/__tests__/labels.test.ts`:

```typescript
import { describe, expect, test } from "vitest";

import { AGENT_LABEL, LOOP_ROLE_LABEL } from "../agent-labels";
import { DISPLAY_STAGE_LABEL, DISPLAY_STAGE_ORDER, toDisplayStage } from "../stage-labels";

describe("display stages", () => {
  test("classifying and retrieving fold into 'matching'", () => {
    expect(toDisplayStage("classifying")).toBe("matching");
    expect(toDisplayStage("retrieving")).toBe("matching");
  });
  test("prep stages fold into 'prep'", () => {
    expect(toDisplayStage("queued")).toBe("prep");
    expect(toDisplayStage("format_conversion")).toBe("prep");
  });
  test("comparing maps to comparing", () => {
    expect(toDisplayStage("comparing")).toBe("comparing");
  });
  test("order excludes prep and done", () => {
    expect(DISPLAY_STAGE_ORDER).toEqual(["reading", "extracting", "matching", "comparing", "assembling"]);
    expect(DISPLAY_STAGE_LABEL.comparing).toBe("표준·판례 대조");
  });
});

describe("agent + loop labels", () => {
  test("agent display names are friendly", () => {
    expect(AGENT_LABEL.a.name).toBe("기준 검토");
    expect(AGENT_LABEL.judge.name).toBe("종합 검토");
  });
  test("loop role labels", () => {
    expect(LOOP_ROLE_LABEL.act).toBe("행동");
    expect(LOOP_ROLE_LABEL.improve).toBe("개선");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/i18n/__tests__/labels.test.ts`
Expected: FAIL — cannot import `agent-labels` / `toDisplayStage`

- [ ] **Step 3: Extend stage-labels.ts**

Append to `frontend/src/i18n/stage-labels.ts`:

```typescript
export type DisplayStage =
  | "prep"
  | "reading"
  | "extracting"
  | "matching"
  | "comparing"
  | "assembling"
  | "done";

export const DISPLAY_STAGE_LABEL: Record<DisplayStage, string> = {
  prep: "준비 중",
  reading: "문서 읽기",
  extracting: "항목 추출",
  matching: "근거 매칭",
  comparing: "표준·판례 대조",
  assembling: "리포트 정리",
  done: "분석 완료",
};

export const DISPLAY_STAGE_ORDER: DisplayStage[] = [
  "reading",
  "extracting",
  "matching",
  "comparing",
  "assembling",
];

export function toDisplayStage(stage: JobStage): DisplayStage {
  switch (stage) {
    case "queued":
    case "format_conversion":
    case "validate_post_conversion":
      return "prep";
    case "parsing":
      return "reading";
    case "extracting":
      return "extracting";
    case "classifying":
    case "retrieving":
      return "matching";
    case "comparing":
      return "comparing";
    case "assembling":
      return "assembling";
    case "done":
      return "done";
  }
}
```

- [ ] **Step 4: Create agent-labels.ts**

Create `frontend/src/i18n/agent-labels.ts`:

```typescript
import type { AgentId, LoopRole } from "@/features/analyze/agentState";

export const AGENT_LABEL: Record<AgentId, { name: string; role: string }> = {
  a: { name: "기준 검토", role: "표준계약서 대조" },
  b: { name: "사례 검토", role: "판례·업종 통계" },
  judge: { name: "종합 검토", role: "결론 정리" },
  verifier: { name: "표현 점검", role: "법률 표현 검사" },
};

export const LOOP_ROLE_LABEL: Record<LoopRole, string> = {
  act: "행동",
  judge: "판단",
  verify: "검증",
  improve: "개선",
};

export const LOOP_ROLE_CLASS: Record<LoopRole, string> = {
  act: "loop-tag-act",
  judge: "loop-tag-judge",
  verify: "loop-tag-verify",
  improve: "loop-tag-improve",
};
```

- [ ] **Step 5: Run test to verify it passes**

Run: `cd frontend && pnpm test src/i18n/__tests__/labels.test.ts`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add frontend/src/i18n/stage-labels.ts frontend/src/i18n/agent-labels.ts frontend/src/i18n/__tests__/labels.test.ts
git commit -m "feat(i18n): 표시 단계 + 에이전트 + loop 역할 라벨"
```

---

### Task 8: globals.css — conveyor / slot / master-detail / loop-tag 스타일

**Files:**
- Modify: `frontend/src/globals.css`

- [ ] **Step 1: Append the styles**

Append to the end of `frontend/src/globals.css`:

```css
/* analyze redesign — conveyor */
.conveyor { display: flex; align-items: center; justify-content: center; gap: 0; }
.conveyor-arrow { flex: none; color: #CBD5E1; font-size: 14px; padding: 0 4px; }
.conveyor-arrow.live { color: #2563EB; }
.conveyor-side {
  flex: none; width: 96px; border-radius: 9px; border: 1px solid #E2E8F0;
  background: #fff; padding: 9px 8px; text-align: center;
}
.conveyor-side.done { opacity: 0.5; }
.conveyor-side.todo { opacity: 0.4; }
.conveyor-side .cs-name { font-size: 10px; font-weight: 700; color: #0F172A; }
.conveyor-side .cs-state { font-size: 8px; color: #94A3B8; margin-top: 3px; }

/* analyze redesign — fixed slot */
.slot { position: relative; }
.slot-pin {
  position: absolute; top: -10px; left: 18px; z-index: 2;
  font-size: 8.5px; font-weight: 700; letter-spacing: 0.06em; color: #2563EB;
  background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 999px; padding: 2px 9px;
}
.slot-frame {
  border: 1.5px dashed #BFDBFE; border-radius: 16px; padding: 8px;
  background: rgba(239, 246, 255, 0.35);
}

/* analyze redesign — generic stage card */
.stage-card {
  background: #fff; border: 1px solid #E2E8F0; border-radius: 14px;
  padding: 16px 18px; box-shadow: 0 1px 0 rgba(15, 23, 42, 0.03);
}
.stage-card .sc-title { font-size: 14px; font-weight: 700; color: #0F172A; }
.stage-card .sc-sub { font-size: 11px; color: #64748B; margin-top: 2px; }
.stage-card .sc-tech {
  display: inline-block; font-size: 9.5px; font-weight: 600; letter-spacing: 0.04em;
  color: #0369A1; background: #EFF6FF; border: 1px solid #BFDBFE;
  border-radius: 5px; padding: 2px 7px;
}
.pii-box {
  margin-top: 11px; background: #ECFDF5; border: 1px solid #A7F3D0;
  border-radius: 9px; padding: 10px 12px;
}
.pii-box .pii-h { font-size: 11.5px; font-weight: 700; color: #047857; }
.pii-box .pii-t { font-size: 10.5px; color: #065F46; margin-top: 4px; line-height: 1.5; }
.pii-box .pii-chips { display: flex; gap: 5px; margin-top: 7px; flex-wrap: wrap; }
.pii-box .pii-chip {
  font-size: 9.5px; background: #fff; border: 1px solid #A7F3D0;
  color: #047857; border-radius: 999px; padding: 2px 8px;
}

/* analyze redesign — master-detail */
.md-bar { display: grid; grid-template-columns: 30% 70%; border-top: 1px solid #F1F5F9; }
.md-list {
  border-right: 1px solid #F1F5F9; padding: 10px 8px;
  background: rgba(248, 250, 252, 0.5);
}
.md-list-l {
  font-size: 10px; font-weight: 600; letter-spacing: 0.14em;
  text-transform: uppercase; color: #94A3B8; padding: 0 6px 8px;
}
.md-li {
  display: flex; align-items: center; justify-content: space-between; gap: 6px;
  font-size: 11.5px; color: #475569; padding: 6px 8px; border-radius: 7px;
  cursor: pointer; background: transparent; border: 1px solid transparent; width: 100%; text-align: left;
}
.md-li .dot { width: 6px; height: 6px; border-radius: 50%; flex: none; }
.md-li.done .dot { background: #047857; }
.md-li.running .dot { background: #0F172A; }
.md-li.pending .dot { background: #CBD5E1; }
.md-li.sel { background: #fff; border-color: #BFDBFE; color: #0F172A; font-weight: 600; }
.md-li .flag { color: #B45309; font-weight: 700; }
.md-detail { padding: 14px 18px; }

/* analyze redesign — loop role tag */
.loop-tag {
  font-size: 9.5px; font-weight: 700; padding: 2px 7px; border-radius: 5px;
  color: #fff; letter-spacing: 0.02em;
}
.loop-tag-act { background: #0369A1; }
.loop-tag-judge { background: #0F172A; }
.loop-tag-verify { background: #A16207; }
.loop-tag-improve { background: #D97706; }
.loop-verdict {
  display: inline-flex; align-items: center; gap: 3px; font-size: 9.5px;
  font-weight: 700; padding: 2px 7px; border-radius: 999px; margin-left: 6px;
}
.loop-verdict.pass { background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
.loop-verdict.rw { background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }
.loop-improve-divider {
  display: flex; align-items: center; gap: 8px; margin: 8px 0;
  font-size: 10.5px; color: #B45309;
}
.loop-improve-divider .ln { flex: 1; height: 1px; background: #FDE68A; }

/* analyze redesign — improve edge on topology */
.edge.improve { stroke: #D97706; stroke-dasharray: 5 3; }
```

- [ ] **Step 2: Verify build still compiles**

Run: `cd frontend && pnpm build`
Expected: build succeeds (CSS is appended, no JS change yet)

- [ ] **Step 3: Commit**

```bash
git add frontend/src/globals.css
git commit -m "feat(analyze): conveyor / slot / master-detail / loop-tag CSS"
```

---

## Phase 4 — 프론트: leaf 컴포넌트

### Task 9: LoopTopology — 4노드 그래프 + 개선 엣지

**Files:**
- Create: `frontend/src/features/analyze/LoopTopology.tsx`
- Test: `frontend/src/features/analyze/__tests__/LoopTopology.test.tsx`

- [ ] **Step 1: Write the failing test**

Create `frontend/src/features/analyze/__tests__/LoopTopology.test.tsx`:

```typescript
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { LoopTopology } from "../LoopTopology";
import type { CellSlice } from "../agentState";

function cell(overrides: Partial<CellSlice> = {}): CellSlice {
  const blank = { status: "pending" as const, subtasks: [] };
  return {
    cell_id: "c1", cell_index: 0, title: "제1조", clause_ref: "§1", status: "running",
    agents: { a: { ...blank }, b: { ...blank }, judge: { ...blank }, verifier: { ...blank } },
    loop_turns: [], pending_rewrite: false, rewrite_attempts: 0,
    ...overrides,
  };
}

describe("LoopTopology", () => {
  test("renders four named nodes", () => {
    const { container } = render(<LoopTopology cell={cell()} />);
    const text = container.textContent ?? "";
    expect(text).toContain("기준 검토");
    expect(text).toContain("종합 검토");
    expect(text).toContain("표현 점검");
  });

  test("shows the improve edge when rewrite_attempts > 0", () => {
    const { container } = render(<LoopTopology cell={cell({ rewrite_attempts: 1 })} />);
    expect(container.querySelector(".edge.improve")).not.toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/LoopTopology.test.tsx`
Expected: FAIL — cannot find `../LoopTopology`

- [ ] **Step 3: Create LoopTopology.tsx**

Create `frontend/src/features/analyze/LoopTopology.tsx`. This supersedes `Topology.tsx` — 4 nodes, friendly labels, spaced A/B, an `improve` edge that is solid when `rewrite_attempts > 0` else faded:

```tsx
import type { AgentId, CellSlice } from "./agentState";
import { AGENT_LABEL } from "@/i18n/agent-labels";

const NODES: { id: AgentId; x: number; y: number; letter: string }[] = [
  { id: "a", x: 120, y: 48, letter: "기" },
  { id: "b", x: 120, y: 108, letter: "사" },
  { id: "judge", x: 400, y: 78, letter: "종" },
  { id: "verifier", x: 630, y: 78, letter: "점" },
];

const EDGES: { d: string; from: AgentId; to: AgentId }[] = [
  { d: "M 150 50 Q 320 64 372 74", from: "a", to: "judge" },
  { d: "M 150 106 Q 320 92 372 82", from: "b", to: "judge" },
  { d: "M 428 78 L 602 78", from: "judge", to: "verifier" },
];

function nodeClass(cell: CellSlice, id: AgentId): string {
  return `node ${cell.agents[id].status}`;
}

function edgeClass(cell: CellSlice, from: AgentId, to: AgentId): string {
  const f = cell.agents[from].status;
  const t = cell.agents[to].status;
  if (f === "done" && t === "done") return "edge done";
  if (f === "done" && t === "running") return "edge inflight";
  return "edge";
}

export function LoopTopology({ cell }: { cell: CellSlice }) {
  const improved = cell.rewrite_attempts > 0;
  return (
    <svg
      data-testid="loop-topology"
      viewBox="0 0 760 150"
      role="img"
      aria-label="에이전트 검토 흐름"
      className="topo-svg"
    >
      {EDGES.map((e) => (
        <path key={`${e.from}-${e.to}`} className={edgeClass(cell, e.from, e.to)} d={e.d} />
      ))}
      <path
        className={improved ? "edge improve" : "edge"}
        style={improved ? undefined : { opacity: 0.25 }}
        d="M 600 100 Q 600 138 460 138 Q 420 138 420 100"
      />
      {NODES.map((n) => (
        <g key={n.id} className={nodeClass(cell, n.id)} transform={`translate(${n.x} ${n.y})`}>
          <circle className="disc" r={22} />
          <text className="icon-letter" y={5} textAnchor="middle" fontSize={13} fontWeight={700}>
            {n.letter}
          </text>
          <text className="name" x={0} y={42} textAnchor="middle">
            {AGENT_LABEL[n.id].name}
          </text>
          <text className="role" x={0} y={56} textAnchor="middle">
            {AGENT_LABEL[n.id].role}
          </text>
        </g>
      ))}
    </svg>
  );
}
```

Note: `.icon-letter` in globals.css sets `color`; for `<text>` use `fill` via the existing `.node text.name`/`.node .icon-letter` rules — `.node .icon-letter { fill: #64748B; }` already applies because the element is inside `.node`. The existing globals.css `.node .icon-letter { color: ... }` targets `<use>`; add nothing — the `.node text` rules cover `fill`. If the letter color does not change with state, add to globals.css under Task 8 follow-up: `.node text.icon-letter{fill:#64748B}.node.running text.icon-letter{fill:#fff}.node.done text.icon-letter{fill:#fff}` — apply this only if the render test of Task 16 surfaces a visual defect.

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/LoopTopology.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/LoopTopology.tsx frontend/src/features/analyze/__tests__/LoopTopology.test.tsx
git commit -m "feat(analyze): LoopTopology — 친근한 이름 4노드 + 개선 엣지"
```

---

### Task 10: LoopConversation — loop 대화 피드

**Files:**
- Create: `frontend/src/features/analyze/LoopConversation.tsx`
- Test: `frontend/src/features/analyze/__tests__/LoopConversation.test.tsx`

- [ ] **Step 1: Write the failing test**

Create `frontend/src/features/analyze/__tests__/LoopConversation.test.tsx`:

```typescript
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { LoopConversation } from "../LoopConversation";
import type { LoopTurn } from "../agentState";

describe("LoopConversation", () => {
  test("renders role tags and human-readable body, never raw JSON", () => {
    const turns: LoopTurn[] = [
      { role: "act", agent_id: "a", body: { diff: "표준과 차이 있음", rationale: "..." } },
      { role: "judge", agent_id: "judge", body: { summary: "확인 필요", recommendation: "변호사 상담" } },
      { role: "verify", agent_id: "verifier", verdict: "pass", flags: [] },
    ];
    const { container } = render(<LoopConversation turns={turns} />);
    const text = container.textContent ?? "";
    expect(text).toContain("행동");
    expect(text).toContain("판단");
    expect(text).toContain("검증");
    expect(text).toContain("표준과 차이 있음");
    expect(text).toContain("확인 필요");
    expect(text).not.toContain("{");
    expect(text).not.toContain("rationale");
  });

  test("shows improve divider before an improve turn and a rewrite verdict badge", () => {
    const turns: LoopTurn[] = [
      { role: "judge", agent_id: "judge", body: { summary: "초안" } },
      { role: "verify", agent_id: "verifier", verdict: "rewrite", flags: ["단정 표현"] },
      { role: "improve", agent_id: "judge", body: { summary: "재작성본" } },
    ];
    const { container } = render(<LoopConversation turns={turns} />);
    expect(container.querySelector(".loop-improve-divider")).not.toBeNull();
    expect(container.querySelector(".loop-verdict.rw")).not.toBeNull();
    expect((container.textContent ?? "")).toContain("개선");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/LoopConversation.test.tsx`
Expected: FAIL — cannot find `../LoopConversation`

- [ ] **Step 3: Create LoopConversation.tsx**

Create `frontend/src/features/analyze/LoopConversation.tsx`. It renders each `LoopTurn` as a `msg-row`/`bubble`, never dumps raw JSON, draws a divider before `improve` turns, and a verdict badge for `verify` turns:

```tsx
import { Fragment } from "react";

import { AGENT_LABEL, LOOP_ROLE_CLASS, LOOP_ROLE_LABEL } from "@/i18n/agent-labels";

import type { LoopTurn } from "./agentState";

function readableBody(body: Record<string, unknown> | undefined): string {
  if (!body) return "";
  const summary = typeof body.summary === "string" ? body.summary : "";
  const diff = typeof body.diff === "string" ? body.diff : "";
  const rationale = typeof body.rationale === "string" ? body.rationale : "";
  const reco = typeof body.recommendation === "string" ? body.recommendation : "";
  const main = summary || diff || rationale;
  if (main && reco) return `${main} 권장: ${reco}`;
  return main || reco;
}

function VerifyBubble({ turn }: { turn: LoopTurn }) {
  const pass = turn.verdict === "pass";
  const flagText = turn.flags && turn.flags.length > 0 ? turn.flags.join(", ") : "지적 사항 없음";
  return (
    <div className="bubble">
      <div className="bubble-head">
        <span className={`loop-tag ${LOOP_ROLE_CLASS.verify}`}>{LOOP_ROLE_LABEL.verify}</span>
        <span className="bubble-name">{AGENT_LABEL.verifier.name}</span>
        <span className="bubble-role">rule engine</span>
      </div>
      <div className="bubble-body">
        {flagText}
        <span className={`loop-verdict ${pass ? "pass" : "rw"}`}>
          {pass ? "통과" : "재작성 요청"}
        </span>
      </div>
    </div>
  );
}

function TurnRow({ turn }: { turn: LoopTurn }) {
  if (turn.role === "verify") {
    return (
      <div className="msg-row" data-testid="loop-turn-verify">
        <div className="avatar-wrap verifier">
          <div className="avatar">점</div>
        </div>
        <VerifyBubble turn={turn} />
      </div>
    );
  }
  const label = AGENT_LABEL[turn.agent_id];
  const roleClass = turn.role === "improve" ? LOOP_ROLE_CLASS.improve : turn.role === "judge" ? LOOP_ROLE_CLASS.judge : LOOP_ROLE_CLASS.act;
  const roleLabel = LOOP_ROLE_LABEL[turn.role];
  const avatarClass = turn.agent_id === "judge" ? "judge" : turn.agent_id;
  const body = readableBody(turn.body);
  return (
    <div className="msg-row" data-testid={`loop-turn-${turn.role}`}>
      <div className={`avatar-wrap ${avatarClass}`}>
        <div className="avatar">{turn.agent_id === "a" ? "기" : turn.agent_id === "b" ? "사" : "종"}</div>
      </div>
      <div className={`bubble`}>
        <div className="bubble-head">
          <span className={`loop-tag ${roleClass}`}>{roleLabel}</span>
          <span className="bubble-name">{label.name}</span>
          <span className="bubble-role">{label.role}</span>
        </div>
        <div className={`bubble-body${turn.agent_id === "judge" ? " judge" : ""}`}>
          {body || <span className="typing-dots"><span /><span /><span /></span>}
        </div>
      </div>
    </div>
  );
}

export function LoopConversation({ turns }: { turns: LoopTurn[] }) {
  return (
    <div data-testid="loop-conversation">
      {turns.map((turn, i) => (
        <Fragment key={i}>
          {turn.role === "improve" && (
            <div className="loop-improve-divider">
              <span className="ln" /> 개선 — 검증 지적을 반영해 다시 작성 <span className="ln" />
            </div>
          )}
          <TurnRow turn={turn} />
        </Fragment>
      ))}
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/LoopConversation.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/LoopConversation.tsx frontend/src/features/analyze/__tests__/LoopConversation.test.tsx
git commit -m "feat(analyze): LoopConversation — loop 역할 태그 대화 피드, raw JSON 미노출"
```

---

### Task 11: ClauseList — 안정 조항 리스트 (마스터)

**Files:**
- Create: `frontend/src/features/analyze/ClauseList.tsx`
- Test: `frontend/src/features/analyze/__tests__/ClauseList.test.tsx`

- [ ] **Step 1: Write the failing test**

Create `frontend/src/features/analyze/__tests__/ClauseList.test.tsx`:

```typescript
import { fireEvent, render } from "@testing-library/react";
import { describe, expect, test, vi } from "vitest";

import { ClauseList } from "../ClauseList";
import type { CellSlice } from "../agentState";

function cell(id: string, index: number, over: Partial<CellSlice> = {}): CellSlice {
  const blank = { status: "pending" as const, subtasks: [] };
  return {
    cell_id: id, cell_index: index, title: `제${index + 1}조`, clause_ref: `§${index + 1}`,
    status: "done", agents: { a: { ...blank }, b: { ...blank }, judge: { ...blank }, verifier: { ...blank } },
    loop_turns: [], pending_rewrite: false, rewrite_attempts: 0, ...over,
  };
}

describe("ClauseList", () => {
  test("renders one row per cell and flags rewritten clauses", () => {
    const cells = [cell("c1", 0), cell("c2", 1, { rewrite_attempts: 1 })];
    const { container, getByText } = render(
      <ClauseList cells={cells} selectedId="c1" onSelect={() => {}} />,
    );
    expect(container.querySelectorAll(".md-li")).toHaveLength(2);
    expect(getByText("제2조").parentElement?.textContent).toContain("!");
  });

  test("clicking a row calls onSelect with that cell id", () => {
    const onSelect = vi.fn();
    const cells = [cell("c1", 0), cell("c2", 1)];
    const { getByText } = render(
      <ClauseList cells={cells} selectedId="c1" onSelect={onSelect} />,
    );
    fireEvent.click(getByText("제2조"));
    expect(onSelect).toHaveBeenCalledWith("c2");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/ClauseList.test.tsx`
Expected: FAIL — cannot find `../ClauseList`

- [ ] **Step 3: Create ClauseList.tsx**

Create `frontend/src/features/analyze/ClauseList.tsx`:

```tsx
import type { CellSlice } from "./agentState";

interface Props {
  cells: CellSlice[];
  selectedId: string | null;
  onSelect: (cellId: string) => void;
}

export function ClauseList({ cells, selectedId, onSelect }: Props) {
  return (
    <div className="md-list" data-testid="clause-list">
      <div className="md-list-l">
        조항 {cells.filter((c) => c.status === "done").length}/{cells.length}
      </div>
      {cells.map((c) => (
        <button
          key={c.cell_id}
          type="button"
          data-testid={`clause-row-${c.cell_id}`}
          className={`md-li ${c.status}${c.cell_id === selectedId ? " sel" : ""}`}
          onClick={() => onSelect(c.cell_id)}
        >
          <span>
            <span className="dot" /> {c.title}
          </span>
          {c.rewrite_attempts > 0 && <span className="flag">!</span>}
        </button>
      ))}
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/ClauseList.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/ClauseList.tsx frontend/src/features/analyze/__tests__/ClauseList.test.tsx
git commit -m "feat(analyze): ClauseList — 자동 점프 없는 안정 조항 리스트"
```

---

### Task 12: 단계 슬롯 — DocumentReading / Extraction / EvidenceMatching / ReportAssembly

**Files:**
- Create: `frontend/src/features/analyze/slots/DocumentReadingSlot.tsx`
- Create: `frontend/src/features/analyze/slots/ExtractionSlot.tsx`
- Create: `frontend/src/features/analyze/slots/EvidenceMatchingSlot.tsx`
- Create: `frontend/src/features/analyze/slots/ReportAssemblySlot.tsx`
- Test: `frontend/src/features/analyze/__tests__/stageSlots.test.tsx`

- [ ] **Step 1: Write the failing test**

Create `frontend/src/features/analyze/__tests__/stageSlots.test.tsx`:

```typescript
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { DocumentReadingSlot } from "../slots/DocumentReadingSlot";
import { EvidenceMatchingSlot } from "../slots/EvidenceMatchingSlot";
import { ExtractionSlot } from "../slots/ExtractionSlot";
import { ReportAssemblySlot } from "../slots/ReportAssemblySlot";

describe("stage slots", () => {
  test("DocumentReadingSlot names the tech and stage", () => {
    const text = render(<DocumentReadingSlot />).container.textContent ?? "";
    expect(text).toContain("문서 읽기");
    expect(text).toContain("Document Parse");
  });

  test("ExtractionSlot shows the PII protection notice", () => {
    const text = render(<ExtractionSlot />).container.textContent ?? "";
    expect(text).toContain("항목 추출");
    expect(text).toContain("개인정보");
    expect(text).toContain("Information Extract");
  });

  test("EvidenceMatchingSlot shows retrieval progress", () => {
    const text = render(<EvidenceMatchingSlot itemsDone={7} itemsTotal={12} />).container.textContent ?? "";
    expect(text).toContain("근거 매칭");
    expect(text).toContain("7");
    expect(text).toContain("12");
  });

  test("ReportAssemblySlot names Solar Pro 3", () => {
    const text = render(<ReportAssemblySlot />).container.textContent ?? "";
    expect(text).toContain("리포트 정리");
    expect(text).toContain("Solar Pro 3");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/stageSlots.test.tsx`
Expected: FAIL — cannot find the slot modules

- [ ] **Step 3: Create the four slot components**

Create `frontend/src/features/analyze/slots/DocumentReadingSlot.tsx`:

```tsx
export function DocumentReadingSlot() {
  return (
    <div className="stage-card" data-testid="slot-reading">
      <div className="sc-title">
        문서 읽기 <span className="sc-tech">Upstage Document Parse</span>
      </div>
      <div className="sc-sub">계약서의 페이지·표·조항 구조를 인식하는 중입니다.</div>
    </div>
  );
}
```

Create `frontend/src/features/analyze/slots/ExtractionSlot.tsx`:

```tsx
export function ExtractionSlot() {
  return (
    <div className="stage-card" data-testid="slot-extracting">
      <div className="sc-title">
        항목 추출 · 개인정보 보호 <span className="sc-tech">Upstage Information Extract</span>
      </div>
      <div className="sc-sub">계약 핵심 항목을 정형 데이터로 뽑는 중입니다.</div>
      <div className="pii-box">
        <div className="pii-h">개인정보를 가린 뒤 분석을 진행합니다</div>
        <div className="pii-t">
          이름·주소·연락처·주민번호는 분석 파이프라인과 Upstage AI에 전달되기 전 마스킹되고,
          리포트를 만들 때 원래 값으로 복원됩니다.
        </div>
        <div className="pii-chips">
          <span className="pii-chip">이름</span>
          <span className="pii-chip">주소</span>
          <span className="pii-chip">연락처</span>
          <span className="pii-chip">주민번호</span>
        </div>
      </div>
    </div>
  );
}
```

Create `frontend/src/features/analyze/slots/EvidenceMatchingSlot.tsx`:

```tsx
interface Props {
  itemsDone: number | null;
  itemsTotal: number | null;
}

export function EvidenceMatchingSlot({ itemsDone, itemsTotal }: Props) {
  const progress =
    itemsTotal != null ? `${itemsDone ?? 0} / ${itemsTotal} 조항` : "근거 자료를 찾는 중";
  return (
    <div className="stage-card" data-testid="slot-matching">
      <div className="sc-title">
        근거 매칭 <span className="sc-tech">RAG · Chroma + BM25</span>
      </div>
      <div className="sc-sub">
        각 조항에 맞는 표준조항·판례·업종 통계·법령을 검색하는 중입니다. {progress}
      </div>
    </div>
  );
}
```

Create `frontend/src/features/analyze/slots/ReportAssemblySlot.tsx`:

```tsx
export function ReportAssemblySlot() {
  return (
    <div className="stage-card" data-testid="slot-assembling">
      <div className="sc-title">
        리포트 정리 <span className="sc-tech">Solar Pro 3</span>
      </div>
      <div className="sc-sub">조항별 검토 결과를 비교 리포트로 묶는 중입니다.</div>
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/stageSlots.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/slots/ frontend/src/features/analyze/__tests__/stageSlots.test.tsx
git commit -m "feat(analyze): 단계 슬롯 — 문서읽기 / 항목추출+PII / 근거매칭 / 리포트정리"
```

---

## Phase 5 — 프론트: composite + wiring

### Task 13: ClauseLoopDetail — 선택 조항 디테일

**Files:**
- Create: `frontend/src/features/analyze/ClauseLoopDetail.tsx`
- Test: `frontend/src/features/analyze/__tests__/ClauseLoopDetail.test.tsx`

- [ ] **Step 1: Write the failing test**

Create `frontend/src/features/analyze/__tests__/ClauseLoopDetail.test.tsx`:

```typescript
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ClauseLoopDetail } from "../ClauseLoopDetail";
import type { CellSlice } from "../agentState";

function cell(): CellSlice {
  const blank = { status: "done" as const, subtasks: [] };
  return {
    cell_id: "c1", cell_index: 0, title: "제3조 보증금", clause_ref: "§3", status: "running",
    agents: { a: { ...blank }, b: { ...blank }, judge: { ...blank }, verifier: { ...blank } },
    loop_turns: [
      { role: "act", agent_id: "a", body: { diff: "차임 상한 누락" } },
      { role: "judge", agent_id: "judge", body: { summary: "확인 필요" } },
      { role: "verify", agent_id: "verifier", verdict: "pass", flags: [] },
    ],
    pending_rewrite: false, rewrite_attempts: 0,
  };
}

describe("ClauseLoopDetail", () => {
  test("renders the clause title, the topology, and the conversation", () => {
    const { container, getByTestId } = render(<ClauseLoopDetail cell={cell()} />);
    expect((container.textContent ?? "")).toContain("제3조 보증금");
    expect(getByTestId("loop-topology")).not.toBeNull();
    expect(getByTestId("loop-conversation")).not.toBeNull();
  });

  test("renders empty-state when cell is null", () => {
    const { container } = render(<ClauseLoopDetail cell={null} />);
    expect((container.textContent ?? "")).toContain("조항");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/ClauseLoopDetail.test.tsx`
Expected: FAIL — cannot find `../ClauseLoopDetail`

- [ ] **Step 3: Create ClauseLoopDetail.tsx**

Create `frontend/src/features/analyze/ClauseLoopDetail.tsx`:

```tsx
import { LoopConversation } from "./LoopConversation";
import { LoopTopology } from "./LoopTopology";
import type { CellSlice } from "./agentState";

export function ClauseLoopDetail({ cell }: { cell: CellSlice | null }) {
  if (cell === null) {
    return (
      <div className="md-detail" data-testid="clause-loop-detail">
        <p className="text-sm text-slate-500">조항을 선택하면 검토 과정이 표시됩니다.</p>
      </div>
    );
  }
  return (
    <div className="md-detail" data-testid="clause-loop-detail">
      <div className="topology-head" style={{ marginBottom: 8 }}>
        <span className="eyebrow">{cell.title}</span>
        {cell.rewrite_attempts > 0 && (
          <span className="topology-meta">개선 {cell.rewrite_attempts}회</span>
        )}
      </div>
      <LoopTopology cell={cell} />
      <div style={{ marginTop: 10 }}>
        <LoopConversation turns={cell.loop_turns} />
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/ClauseLoopDetail.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/ClauseLoopDetail.tsx frontend/src/features/analyze/__tests__/ClauseLoopDetail.test.tsx
git commit -m "feat(analyze): ClauseLoopDetail — 토폴로지 + loop 대화 디테일"
```

---

### Task 14: ComparingSlot — 마스터-디테일 컨테이너

**Files:**
- Create: `frontend/src/features/analyze/slots/ComparingSlot.tsx`
- Test: `frontend/src/features/analyze/__tests__/ComparingSlot.test.tsx`

- [ ] **Step 1: Write the failing test**

Create `frontend/src/features/analyze/__tests__/ComparingSlot.test.tsx`:

```typescript
import { fireEvent, render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ComparingSlot } from "../slots/ComparingSlot";
import type { CellSlice } from "../agentState";

function cell(id: string, index: number, status: CellSlice["status"]): CellSlice {
  const blank = { status: "pending" as const, subtasks: [] };
  return {
    cell_id: id, cell_index: index, title: `제${index + 1}조`, clause_ref: `§${index + 1}`,
    status, agents: { a: { ...blank }, b: { ...blank }, judge: { ...blank }, verifier: { ...blank } },
    loop_turns: [], pending_rewrite: false, rewrite_attempts: 0,
  };
}

describe("ComparingSlot", () => {
  test("defaults selection to the latest done cell, not whatever is running", () => {
    const cells = [cell("c1", 0, "done"), cell("c2", 1, "done"), cell("c3", 2, "running")];
    const { getByTestId } = render(<ComparingSlot cells={cells} />);
    expect(getByTestId("clause-row-c2").className).toContain("sel");
  });

  test("clicking a clause row switches the detail and never auto-jumps back", () => {
    const cells = [cell("c1", 0, "done"), cell("c2", 1, "done")];
    const { getByTestId, rerender } = render(<ComparingSlot cells={cells} />);
    fireEvent.click(getByTestId("clause-row-c1"));
    expect(getByTestId("clause-row-c1").className).toContain("sel");
    // a new running cell arrives — selection must stay on c1
    rerender(<ComparingSlot cells={[...cells, cell("c3", 2, "running")]} />);
    expect(getByTestId("clause-row-c1").className).toContain("sel");
  });

  test("renders nothing meaningful when there are no cells yet", () => {
    const { container } = render(<ComparingSlot cells={[]} />);
    expect((container.textContent ?? "")).toContain("조항");
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/ComparingSlot.test.tsx`
Expected: FAIL — cannot find `../slots/ComparingSlot`

- [ ] **Step 3: Create ComparingSlot.tsx**

Create `frontend/src/features/analyze/slots/ComparingSlot.tsx`. The selection rule: user selection wins; if the user has not picked, default to the latest `done` cell, else the first cell. A new running cell must never change an existing selection.

```tsx
import { useEffect, useRef, useState } from "react";

import { ClauseList } from "../ClauseList";
import { ClauseLoopDetail } from "../ClauseLoopDetail";
import type { CellSlice } from "../agentState";

function latestDoneId(cells: CellSlice[]): string | null {
  let id: string | null = null;
  for (const c of cells) {
    if (c.status === "done") id = c.cell_id;
  }
  return id ?? cells[0]?.cell_id ?? null;
}

export function ComparingSlot({ cells }: { cells: CellSlice[] }) {
  const [userSelectedId, setUserSelectedId] = useState<string | null>(null);
  const autoId = latestDoneId(cells);
  const selectedId = userSelectedId ?? autoId;

  // keep userSelectedId valid: if the selected cell disappears, drop it
  const idsKey = cells.map((c) => c.cell_id).join(",");
  const prevIdsKey = useRef(idsKey);
  useEffect(() => {
    if (prevIdsKey.current !== idsKey) {
      prevIdsKey.current = idsKey;
      if (userSelectedId && !cells.some((c) => c.cell_id === userSelectedId)) {
        setUserSelectedId(null);
      }
    }
  }, [idsKey, userSelectedId, cells]);

  const selectedCell = cells.find((c) => c.cell_id === selectedId) ?? null;

  if (cells.length === 0) {
    return (
      <div className="stage-card" data-testid="slot-comparing">
        <div className="sc-title">표준·판례 대조</div>
        <div className="sc-sub">조항을 검토할 준비를 하는 중입니다.</div>
      </div>
    );
  }

  return (
    <div className="deluxe" data-testid="slot-comparing">
      <div className="topology" style={{ paddingBottom: 4 }}>
        <span className="eyebrow">
          표준·판례 대조 · {cells.filter((c) => c.status === "done").length}/{cells.length} 조항
        </span>
      </div>
      <div className="md-bar">
        <ClauseList cells={cells} selectedId={selectedId} onSelect={setUserSelectedId} />
        <ClauseLoopDetail cell={selectedCell} />
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/ComparingSlot.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/slots/ComparingSlot.tsx frontend/src/features/analyze/__tests__/ComparingSlot.test.tsx
git commit -m "feat(analyze): ComparingSlot — 마스터-디테일, 자동 점프 없는 선택"
```

---

### Task 15: StageConveyor — 컨베이어 레일

**Files:**
- Create: `frontend/src/features/analyze/StageConveyor.tsx`
- Test: `frontend/src/features/analyze/__tests__/StageConveyor.test.tsx`

- [ ] **Step 1: Write the failing test**

Create `frontend/src/features/analyze/__tests__/StageConveyor.test.tsx`:

```typescript
import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { StageConveyor } from "../StageConveyor";
import type { CellSlice } from "../agentState";
import type { AnalyzeState } from "../state";

function streaming(stage: AnalyzeState extends infer _ ? string : never, cells: CellSlice[] = []): Extract<AnalyzeState, { status: "streaming" }> {
  return {
    status: "streaming", jobId: "j1", stage: stage as never, stageLabel: "",
    progress: [], itemsDone: null, itemsTotal: null, isCatchUpPending: false,
    cells, active_cell_index: null,
    prep_started_at: 0, prep_ended_at: null, prep_duration_ms: null,
  };
}

describe("StageConveyor", () => {
  test("routes the reading stage to the document-reading slot", () => {
    const { getByTestId } = render(<StageConveyor state={streaming("parsing")} />);
    expect(getByTestId("slot-reading")).not.toBeNull();
  });

  test("routes classifying and retrieving both to the matching slot", () => {
    expect(render(<StageConveyor state={streaming("classifying")} />).getByTestId("slot-matching")).not.toBeNull();
    expect(render(<StageConveyor state={streaming("retrieving")} />).getByTestId("slot-matching")).not.toBeNull();
  });

  test("routes the comparing stage to the comparing slot and shows side cards", () => {
    const { getByTestId, container } = render(<StageConveyor state={streaming("comparing")} />);
    expect(getByTestId("slot-comparing")).not.toBeNull();
    expect(container.querySelectorAll(".conveyor-side").length).toBeGreaterThan(0);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/StageConveyor.test.tsx`
Expected: FAIL — cannot find `../StageConveyor`

- [ ] **Step 3: Create StageConveyor.tsx**

Create `frontend/src/features/analyze/StageConveyor.tsx`. It maps the current `JobStage` to a `DisplayStage`, renders done stages as faded left cards, the active stage's slot in the fixed center, and todo stages as faded right cards:

```tsx
import {
  DISPLAY_STAGE_LABEL,
  DISPLAY_STAGE_ORDER,
  toDisplayStage,
  type DisplayStage,
} from "@/i18n/stage-labels";

import { ComparingSlot } from "./slots/ComparingSlot";
import { DocumentReadingSlot } from "./slots/DocumentReadingSlot";
import { EvidenceMatchingSlot } from "./slots/EvidenceMatchingSlot";
import { ExtractionSlot } from "./slots/ExtractionSlot";
import { ReportAssemblySlot } from "./slots/ReportAssemblySlot";
import type { AnalyzeState } from "./state";

type ConveyorState = Extract<
  AnalyzeState,
  { status: "streaming" | "cancel_requested" | "tier1_fake" }
>;

function SideCard({ stage, kind }: { stage: DisplayStage; kind: "done" | "todo" }) {
  return (
    <div className={`conveyor-side ${kind}`}>
      <div className="cs-name">{DISPLAY_STAGE_LABEL[stage]}</div>
      <div className="cs-state">{kind === "done" ? "완료" : "대기"}</div>
    </div>
  );
}

function ActiveSlot({ display, state }: { display: DisplayStage; state: ConveyorState }) {
  switch (display) {
    case "reading":
      return <DocumentReadingSlot />;
    case "extracting":
      return <ExtractionSlot />;
    case "matching":
      return <EvidenceMatchingSlot itemsDone={state.itemsDone} itemsTotal={state.itemsTotal} />;
    case "comparing":
      return <ComparingSlot cells={state.cells} />;
    case "assembling":
      return <ReportAssemblySlot />;
    case "prep":
    case "done":
      return <DocumentReadingSlot />;
  }
}

export function StageConveyor({ state }: { state: ConveyorState }) {
  const display = toDisplayStage(state.stage);
  // prep folds visually into "문서 읽기" being the active card
  const activeIndex = display === "prep" ? 0 : DISPLAY_STAGE_ORDER.indexOf(display);
  const doneStages = DISPLAY_STAGE_ORDER.slice(0, Math.max(activeIndex, 0));
  const todoStages = DISPLAY_STAGE_ORDER.slice(activeIndex + 1);

  return (
    <div data-testid="stage-conveyor">
      <div className="conveyor">
        {doneStages.map((s) => (
          <span key={s} style={{ display: "flex", alignItems: "center" }}>
            <SideCard stage={s} kind="done" />
            <span className="conveyor-arrow">→</span>
          </span>
        ))}
        <span className="conveyor-arrow live">→</span>
        <div className="slot" style={{ flex: "none", width: 560, maxWidth: "70%" }}>
          <div className="slot-pin">현재 단계 · 고정</div>
          <div className="slot-frame">
            <ActiveSlot display={display} state={state} />
          </div>
        </div>
        {todoStages.map((s) => (
          <span key={s} style={{ display: "flex", alignItems: "center" }}>
            <span className="conveyor-arrow">→</span>
            <SideCard stage={s} kind="todo" />
          </span>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/StageConveyor.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/features/analyze/StageConveyor.tsx frontend/src/features/analyze/__tests__/StageConveyor.test.tsx
git commit -m "feat(analyze): StageConveyor — 고정 슬롯 컨베이어 레일"
```

---

### Task 16: AnalyzePage 재배선 + 폐기 컴포넌트 제거

**Files:**
- Modify: `frontend/src/features/analyze/AnalyzePage.tsx`
- Delete: `CellPager.tsx`, `StageProgress.tsx`, `ComparingDeluxe.tsx`, `AgentBubble.tsx`, `AgentIcon.tsx`, `Topology.tsx`, `DeluxeReconnectingPlaceholder.tsx` and their `__tests__` files
- Test: `frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx`

- [ ] **Step 1: Update AnalyzePage test**

In `frontend/src/features/analyze/__tests__/AnalyzePage.test.tsx`, replace assertions that reference the old structure (`StageProgress`, `ComparingDeluxe`, `page-head`) so a `streaming` state renders the conveyor. Add/replace with:

```typescript
test("streaming state renders the stage conveyor", () => {
  // build a streaming state via the reducer or the test's existing helper, stage = "comparing"
  // render <AnalyzePage /> with that state (reuse the file's existing render+mock setup)
  // then:
  expect(screen.getByTestId("stage-conveyor")).toBeInTheDocument();
});
```

Keep the existing tests for `reconnecting`, `cancelled`, `failed`, `gone`, `spinner` states unchanged — those screens are not replaced.

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && pnpm test src/features/analyze/__tests__/AnalyzePage.test.tsx`
Expected: FAIL — `stage-conveyor` testid not found

- [ ] **Step 3: Rewire AnalyzePage.tsx**

In `frontend/src/features/analyze/AnalyzePage.tsx`:

Replace the imports of `ComparingDeluxe` and `StageProgress` with:

```tsx
import { StageConveyor } from "./StageConveyor";
```

Replace the `PageHead` component's content so it no longer says "MULTI-AGENT HARNESS" — change the eyebrow text to:

```tsx
        <div className="eyebrow flex items-center gap-2.5 mb-2">
          <span className="w-1.5 h-1.5 rounded-full bg-blue-600 liveblip" />
          계약서 검토 중 · AI 검토팀
        </div>
```

Replace the `case "tier1_fake"`, `case "streaming"`, and `case "cancel_requested"` render bodies. For `streaming` and `cancel_requested`:

```tsx
    case "streaming":
      if (state.isCatchUpPending && catchUpTimedOut) return <ReconnectFailScreen />;
      if (state.isCatchUpPending) return <ReconnectingSpinner />;
      return (
        <div data-testid="page-analyze" className="max-w-6xl mx-auto px-6 py-8">
          <PageHead state={state} cancel={cancel} cancelling={false} tier1={false} />
          <StageConveyor state={state} />
        </div>
      );
    case "cancel_requested":
      return (
        <div data-testid="page-analyze" className="max-w-6xl mx-auto px-6 py-8">
          <PageHead state={state} cancel={cancel} cancelling={true} tier1={false} />
          <StageConveyor state={state} />
        </div>
      );
```

For `tier1_fake`:

```tsx
    case "tier1_fake":
      return (
        <div data-testid="page-analyze" className="max-w-6xl mx-auto px-6 py-8">
          <PageHead state={state} cancel={cancel} cancelling={false} tier1={true} />
          <StageConveyor state={state} />
        </div>
      );
```

Leave every other case (`idle`, `uploading`, `opt_in_*`, `cancelled`, `failed`, `gone`, `*_redirect`) unchanged.

- [ ] **Step 4: Delete dead components and their tests**

```bash
cd frontend && rm \
  src/features/analyze/CellPager.tsx \
  src/features/analyze/StageProgress.tsx \
  src/features/analyze/ComparingDeluxe.tsx \
  src/features/analyze/AgentBubble.tsx \
  src/features/analyze/AgentIcon.tsx \
  src/features/analyze/Topology.tsx \
  src/features/analyze/DeluxeReconnectingPlaceholder.tsx \
  src/features/analyze/__tests__/CellPager.test.tsx \
  src/features/analyze/__tests__/StageProgress.test.tsx \
  src/features/analyze/__tests__/ComparingDeluxe.test.tsx \
  src/features/analyze/__tests__/AgentBubble.test.tsx \
  src/features/analyze/__tests__/AgentIcon.test.tsx \
  src/features/analyze/__tests__/Topology.test.tsx
```

If `AnalyzePage.tsx` still imports `DeluxeReconnectingPlaceholder` indirectly, it does not — only `ComparingDeluxe` did. Search for any remaining import of a deleted module: `cd frontend && grep -rn "ComparingDeluxe\|StageProgress\|CellPager\|AgentBubble\|AgentIcon\|DeluxeReconnectingPlaceholder\|from \"./Topology\"" src/` — there must be zero hits outside the new `LoopTopology`.

- [ ] **Step 5: Run the full frontend gate**

Run: `cd frontend && pnpm test && pnpm lint && pnpm typecheck`
Expected: PASS. Fix any remaining references to deleted modules (e.g. snapshots in `__snapshots__` for removed components — delete stale snapshot files).

- [ ] **Step 6: Run the e2e check if present**

Run: `cd frontend && pnpm build`
Expected: build succeeds. (If `e2e/` Playwright specs reference removed test-ids like `stage-cancel-button` or `comparing-deluxe`, update those specs to the new structure: `stage-conveyor`, `slot-comparing`, `clause-row-*`.)

- [ ] **Step 7: Commit**

```bash
git add -A frontend/src/features/analyze/ frontend/src/features/analyze/__tests__/
git commit -m "feat(analyze): AnalyzePage 를 StageConveyor 로 재배선 + 폐기 컴포넌트 제거"
```

---

## Self-Review

**1. Spec coverage:**
- §3 고정 슬롯 컨베이어 → Task 15. 표시 단계 ↔ JobStage 매핑 → Task 7 + Task 15.
- §4 단계별 슬롯 (문서 읽기 / 항목 추출+PII / 근거 매칭 / 리포트 정리) → Task 12. 기술 배지 → Task 12.
- §5 마스터-디테일 → Task 14. loop 토폴로지 → Task 9. loop 대화 피드 + 역할 태그 → Task 10. raw 필드 제거 → Task 10 (`readableBody`). 셀 페이저 폐기 → Task 16 (`CellPager.tsx` 삭제).
- §6 백엔드 SSE 2종 + broadcaster + orchestrator emit → Tasks 1-3. 프론트 수신 계층 → Tasks 4-6.
- §7 컴포넌트 구조 + 폐기 목록 + 코드 식별자 불변 → Tasks 9-16. AgentId/JobStage enum 미변경 — i18n 계층에서만 라벨 매핑 (Task 7).
- §8 상태·엣지 — 기존 상태 화면 유지 → Task 16 (reconnecting/cancelled/failed/gone 미변경). catch-up → Task 16. tier1_fake → Task 15/16.
- §9 디자인 토큰 → Task 8 (globals.css 기존 토큰 재사용).
- §10 테스트 → 각 Task 의 TDD steps + Task 16 전체 게이트.

**2. Placeholder scan:** Task 3 Step 1 의 scripted-llm helper 는 `test_orchestrator.py` 의 기존 패턴 재사용을 명시했고 부재 시 만들 함수의 호출 순서·terminal tool 이름을 적시했다 — 구현 가능한 수준. Task 9 Step 3 의 `.icon-letter` 색상 주석은 조건부 후속(Task 16 게이트에서 결함 확인 시)으로 한정. Task 16 Step 1 은 기존 테스트 파일의 helper 재사용을 전제로 한 부분 코드 — `AnalyzePage.test.tsx` 가 이미 streaming 상태 렌더 패턴을 갖고 있으므로 실행 가능.

**3. Type consistency:** `LoopTurn`/`LoopRole`/`CellSlice` 필드(`loop_turns`, `pending_rewrite`, `rewrite_attempts`)는 Task 5 에서 정의하고 Tasks 9·10·11·13·14 에서 동일 이름으로 소비. `applyAgentVerdict`/`applyAgentRewrite` 시그니처는 Task 5 정의 ↔ Task 6 reducer 호출 일치. `AGENT_VERDICT`/`AGENT_REWRITE` 이벤트 모양은 Task 4 (sseMapper 출력) ↔ Task 6 (`AnalyzeEvent` 정의) 일치. `DisplayStage`/`toDisplayStage`/`DISPLAY_STAGE_ORDER`/`DISPLAY_STAGE_LABEL` 는 Task 7 정의 ↔ Task 15 소비 일치. `AGENT_LABEL`/`LOOP_ROLE_LABEL`/`LOOP_ROLE_CLASS` 는 Task 7 정의 ↔ Tasks 9·10 소비 일치. 백엔드 `AgentVerdictEvent`/`AgentRewriteEvent` 필드는 Task 1 정의 ↔ Task 2 broadcaster ↔ Task 3 orchestrator emit 인자 일치.
