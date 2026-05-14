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
