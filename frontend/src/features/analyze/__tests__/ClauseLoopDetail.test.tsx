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
  test("renders the clause title, the topology, and the conversation", () => {
    const { container, getByTestId } = render(<ClauseLoopDetail cell={cell()} />);
    expect(container.textContent ?? "").toContain("제3조 보증금");
    expect(getByTestId("loop-topology")).not.toBeNull();
    expect(getByTestId("loop-conversation")).not.toBeNull();
  });

  test("shows the rewrite badge when rewrite_attempts > 0", () => {
    const { container } = render(
      <ClauseLoopDetail cell={{ ...cell(), rewrite_attempts: 2 }} />,
    );
    expect(container.textContent ?? "").toContain("개선 2회");
  });

  test("renders empty-state when cell is null", () => {
    const { container, queryByTestId } = render(<ClauseLoopDetail cell={null} />);
    expect(container.textContent ?? "").toContain("검토 과정이 표시됩니다");
    expect(queryByTestId("loop-topology")).toBeNull();
  });
});
