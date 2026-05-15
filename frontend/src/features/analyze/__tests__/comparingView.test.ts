import { describe, expect, test } from "vitest";

import type { CellSlice } from "../agentState";
import { emptyAgentSlice } from "../agentState";
import { splitCells, readableAgentText, doneCellOutcome, doneCellLabel } from "../comparingView";
import type { AgentSlice } from "../agentState";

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
