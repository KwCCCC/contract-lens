import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { StageConveyor } from "../StageConveyor";
import type { CellSlice } from "../agentState";

const baseProps = { itemsDone: null, itemsTotal: null, cells: [] as CellSlice[] };

describe("StageConveyor", () => {
  test("routes the reading stage to the document-reading slot", () => {
    const { getByTestId } = render(<StageConveyor {...baseProps} stage="parsing" />);
    expect(getByTestId("slot-reading")).not.toBeNull();
  });

  test("routes classifying and retrieving both to the matching slot", () => {
    expect(
      render(<StageConveyor {...baseProps} stage="classifying" />).container.querySelector(
        '[data-testid="slot-matching"]',
      ),
    ).not.toBeNull();
    expect(
      render(<StageConveyor {...baseProps} stage="retrieving" />).container.querySelector(
        '[data-testid="slot-matching"]',
      ),
    ).not.toBeNull();
  });

  test("routes the comparing stage to the comparing slot and shows side cards", () => {
    const { getByTestId, container } = render(<StageConveyor {...baseProps} stage="comparing" />);
    expect(getByTestId("slot-comparing")).not.toBeNull();
    expect(container.querySelectorAll(".conveyor-side").length).toBeGreaterThan(0);
  });

  test("comparing shows 3 done + 1 todo side cards", () => {
    const { container } = render(<StageConveyor {...baseProps} stage="comparing" />);
    expect(container.querySelectorAll(".conveyor-side.done")).toHaveLength(3);
    expect(container.querySelectorAll(".conveyor-side.todo")).toHaveLength(1);
  });

  test("done stage shows all 5 stages as done, none todo", () => {
    const { container } = render(<StageConveyor {...baseProps} stage="done" />);
    expect(container.querySelectorAll(".conveyor-side.done")).toHaveLength(5);
    expect(container.querySelectorAll(".conveyor-side.todo")).toHaveLength(0);
  });
});
