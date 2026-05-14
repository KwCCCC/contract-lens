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
    const { container, getByTestId } = render(
      <ClauseList cells={cells} selectedId="c1" onSelect={() => {}} />,
    );
    expect(container.querySelectorAll(".md-li")).toHaveLength(2);
    expect(getByTestId("clause-row-c2").textContent).toContain("!");
    expect(getByTestId("clause-row-c1").textContent).not.toContain("!");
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

  test("applies sel class to the selected row and shows the done count", () => {
    const cells = [cell("c1", 0), cell("c2", 1, { status: "pending" })];
    const { getByTestId, container } = render(
      <ClauseList cells={cells} selectedId="c1" onSelect={() => {}} />,
    );
    expect(getByTestId("clause-row-c1").className).toContain("sel");
    expect(getByTestId("clause-row-c2").className).not.toContain("sel");
    expect(container.querySelector(".md-list-l")?.textContent).toContain("1/2");
  });
});
