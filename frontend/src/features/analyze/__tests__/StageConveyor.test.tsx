import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { StageConveyor } from "../StageConveyor";
import type { CellSlice } from "../agentState";
import type { AnalyzeState, JobStage } from "../state";

function streaming(
  stage: JobStage,
  cells: CellSlice[] = [],
): Extract<AnalyzeState, { status: "streaming" }> {
  return {
    status: "streaming",
    jobId: "j1",
    stage,
    stageLabel: "",
    progress: [],
    itemsDone: null,
    itemsTotal: null,
    isCatchUpPending: false,
    cells,
    active_cell_index: null,
    prep_started_at: 0,
    prep_ended_at: null,
    prep_duration_ms: null,
  };
}

describe("StageConveyor", () => {
  test("routes the reading stage to the document-reading slot", () => {
    const { getByTestId } = render(<StageConveyor state={streaming("parsing")} />);
    expect(getByTestId("slot-reading")).not.toBeNull();
  });

  test("routes classifying and retrieving both to the matching slot", () => {
    const classifying = render(<StageConveyor state={streaming("classifying")} />);
    expect(
      classifying.container.querySelector("[data-testid='slot-matching']"),
    ).not.toBeNull();
    const retrieving = render(<StageConveyor state={streaming("retrieving")} />);
    expect(
      retrieving.container.querySelector("[data-testid='slot-matching']"),
    ).not.toBeNull();
  });

  test("routes the comparing stage to the comparing slot and shows side cards", () => {
    const { getByTestId, container } = render(<StageConveyor state={streaming("comparing")} />);
    expect(getByTestId("slot-comparing")).not.toBeNull();
    expect(container.querySelectorAll(".conveyor-side").length).toBeGreaterThan(0);
  });
});
