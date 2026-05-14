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
});
