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

  test("renders the four loop-role labels", () => {
    const text = render(<LoopTopology cell={cell()} />).container.textContent ?? "";
    expect(text).toContain("행동");
    expect(text).toContain("판단");
    expect(text).toContain("검증");
    expect(text).toContain("개선");
  });

  test("shows the improve edge when rewrite_attempts > 0", () => {
    const { container } = render(<LoopTopology cell={cell({ rewrite_attempts: 1 })} />);
    expect(container.querySelector(".edge.improve")).not.toBeNull();
  });

  test("forward edges reflect agent statuses (done / inflight)", () => {
    const { container } = render(
      <LoopTopology
        cell={cell({
          agents: {
            a: { status: "done", subtasks: [] },
            b: { status: "pending", subtasks: [] },
            judge: { status: "done", subtasks: [] },
            verifier: { status: "running", subtasks: [] },
          },
        })}
      />,
    );
    expect(container.querySelector(".edge.done")).not.toBeNull();
    expect(container.querySelector(".edge.inflight")).not.toBeNull();
  });
});
