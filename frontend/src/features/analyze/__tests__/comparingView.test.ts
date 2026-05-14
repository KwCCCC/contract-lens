import { describe, expect, test } from "vitest";

import type { CellSlice } from "../agentState";
import { emptyAgentSlice } from "../agentState";
import { splitCells, readableAgentText, doneCellVerdictLabel } from "../comparingView";

function cell(over: Partial<CellSlice>): CellSlice {
  return {
    cell_id: "c1",
    cell_index: 0,
    title: "제8조",
    clause_ref: "",
    status: "running",
    agents: emptyAgentSlice(),
    loop_turns: [],
    pending_rewrite: false,
    rewrite_attempts: 0,
    ...over,
  };
}

describe("splitCells", () => {
  test("done / inflight(에이전트 활동 있음) / queued(전부 pending) 로 분리", () => {
    const done = cell({ cell_id: "d", status: "done" });
    const inflight = cell({
      cell_id: "i",
      agents: { ...emptyAgentSlice(), a: { status: "running", subtasks: [] } },
    });
    const queued = cell({ cell_id: "q" }); // 전부 pending
    const r = splitCells([done, inflight, queued]);
    expect(r.done.map((c) => c.cell_id)).toEqual(["d"]);
    expect(r.inflight.map((c) => c.cell_id)).toEqual(["i"]);
    expect(r.queued.map((c) => c.cell_id)).toEqual(["q"]);
  });
});

describe("readableAgentText", () => {
  test("summary/diff/rationale/recommendation 중 사람 텍스트만 추출", () => {
    expect(readableAgentText({ summary: "표준계약서엔 없음" })).toBe("표준계약서엔 없음");
    expect(readableAgentText({ rationale: "근거", recommendation: "확인 필요" })).toBe(
      "근거 권장: 확인 필요",
    );
  });

  test("알 수 없는 형태면 빈 문자열 — raw JSON 절대 노출 안 함", () => {
    expect(readableAgentText({ foo: 1, bar: [2, 3] })).toBe("");
    expect(readableAgentText(undefined)).toBe("");
  });
});

describe("doneCellVerdictLabel", () => {
  test("rewrite 없이 통과", () => {
    const c = cell({
      status: "done",
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }],
    });
    expect(doneCellVerdictLabel(c)).toBe("통과");
  });

  test("rewrite 후 통과", () => {
    const c = cell({
      status: "done",
      rewrite_attempts: 1,
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }],
    });
    expect(doneCellVerdictLabel(c)).toBe("재작성 1회 → 통과");
  });

  test("판정이 pass 가 아니면 검토 실패", () => {
    const c = cell({
      status: "done",
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "fail", flags: [] }],
    });
    expect(doneCellVerdictLabel(c)).toBe("검토 실패");
  });
});
