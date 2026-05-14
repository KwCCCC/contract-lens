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

  test("drops the user selection when the selected cell disappears", () => {
    const cells = [cell("c1", 0, "done"), cell("c2", 1, "done")];
    const { getByTestId, queryByTestId, rerender } = render(<ComparingSlot cells={cells} />);
    fireEvent.click(getByTestId("clause-row-c1"));
    expect(getByTestId("clause-row-c1").className).toContain("sel");
    // c1 is removed from the list — selection must fall back to the auto default (latest done = c2)
    rerender(<ComparingSlot cells={[cell("c2", 1, "done")]} />);
    expect(queryByTestId("clause-row-c1")).toBeNull();
    expect(getByTestId("clause-row-c2").className).toContain("sel");
  });
});
