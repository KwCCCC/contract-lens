import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ClauseLoopDetail } from "../ClauseLoopDetail";
import type { CellSlice } from "../agentState";

function cell(): CellSlice {
  const blank = { status: "done" as const, subtasks: [] };
  return {
    cell_id: "c1",
    cell_index: 0,
    title: "제3조 보증금",
    clause_ref: "§3",
    status: "running",
    agents: { a: { ...blank }, b: { ...blank }, judge: { ...blank }, verifier: { ...blank } },
    loop_turns: [
      { role: "act", agent_id: "a", body: { diff: "차임 상한 누락" } },
      { role: "judge", agent_id: "judge", body: { summary: "확인 필요" } },
      { role: "verify", agent_id: "verifier", verdict: "pass", flags: [] },
    ],
    pending_rewrite: false,
    rewrite_attempts: 0,
  };
}

describe("ClauseLoopDetail", () => {
  test("renders only the conversation feed — topology lives in the slot, not the detail", () => {
    const { container, getByTestId, queryByTestId } = render(<ClauseLoopDetail cell={cell()} />);
    expect(getByTestId("loop-conversation")).not.toBeNull();
    expect(queryByTestId("loop-topology")).toBeNull();
    expect(container.textContent ?? "").toContain("차임 상한 누락");
  });

  test("renders empty-state when cell is null", () => {
    const { container, queryByTestId } = render(<ClauseLoopDetail cell={null} />);
    expect(container.textContent ?? "").toContain("검토 과정이 표시됩니다");
    expect(queryByTestId("loop-conversation")).toBeNull();
  });
});
