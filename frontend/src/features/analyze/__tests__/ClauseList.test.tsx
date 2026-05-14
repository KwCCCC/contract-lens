import { fireEvent, render } from "@testing-library/react";
import { describe, expect, test, vi } from "vitest";

import { ClauseList } from "../ClauseList";
import type { CellSlice } from "../agentState";

function cell(id: string, index: number, over: Partial<CellSlice> = {}): CellSlice {
  const blank = { status: "pending" as const, subtasks: [] };
  return {
    cell_id: id,
    cell_index: index,
    title: `제${index + 1}조`,
    clause_ref: `§${index + 1}`,
    status: "done",
    agents: { a: { ...blank }, b: { ...blank }, judge: { ...blank }, verifier: { ...blank } },
    loop_turns: [],
    pending_rewrite: false,
    rewrite_attempts: 0,
    ...over,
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
