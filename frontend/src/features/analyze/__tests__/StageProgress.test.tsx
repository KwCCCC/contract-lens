import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { STAGE_LABEL_FALLBACK } from "@/i18n/stage-labels";

import { PREP_STAGES, StageProgress, type StageProgressState } from "../StageProgress";
import type { AnalyzeState, JobStage } from "../state";

function streamingState(
  stage: JobStage,
  overrides: Partial<AnalyzeState> = {},
): StageProgressState {
  return {
    status: "streaming",
    jobId: "j",
    stage,
    stageLabel: STAGE_LABEL_FALLBACK[stage],
    progress: [],
    itemsDone: null,
    itemsTotal: null,
    isCatchUpPending: false,
    cells: [],
    active_cell_index: null,
    prep_started_at: 0,
    prep_ended_at: PREP_STAGES.includes(stage) ? null : 1200,
    prep_duration_ms: PREP_STAGES.includes(stage) ? null : 1200,
    ...overrides,
  } as StageProgressState;
}

describe("StageProgress", () => {
  test("stage-row 는 6 개의 step-cell grid 로 렌더", () => {
    const { container } = render(<StageProgress state={streamingState("retrieving")} />);
    const rail = container.querySelector(".stage-row");
    expect(rail).not.toBeNull();
    const cells = rail!.querySelectorAll(".step-cell");
    expect(cells.length).toBe(6);

    const rows = screen.getAllByTestId(/^stage-row-/);
    expect(rows).toHaveLength(6);
    expect(screen.queryByTestId("stage-row-queued")).toBeNull();
    expect(screen.queryByTestId("stage-row-format_conversion")).toBeNull();
    expect(screen.queryByTestId("stage-row-validate_post_conversion")).toBeNull();
  });

  test("displayed stage 진입 시 prep-chip = done", () => {
    render(<StageProgress state={streamingState("retrieving")} />);
    const chip = screen.getByTestId("prep-chip");
    expect(chip).toHaveAttribute("data-status", "done");
  });

  test("prep stage active 시 prep-chip = running + 활성 substage label 노출", () => {
    render(<StageProgress state={streamingState("format_conversion")} />);
    const chip = screen.getByTestId("prep-chip");
    expect(chip).toHaveAttribute("data-status", "running");
    expect(chip).toHaveAttribute("data-active-stage", "format_conversion");
    expect(chip).toHaveTextContent("문서 형식 변환 중");
  });

  test("stage-rail-progress head 가 N/6 표기", () => {
    const { container } = render(<StageProgress state={streamingState("retrieving")} />);
    const head = container.querySelector(".stage-rail-progress");
    expect(head).not.toBeNull();
    expect(head!.textContent).toContain("/");
    expect(head!.textContent).toContain("6");
    expect(head!.textContent).toContain("retrieving");
    const strong = head!.querySelector("strong");
    expect(strong?.textContent).toBe("4");
  });

  test("prep stage 활성 시 stage-rail-progress head 미렌더", () => {
    const { container } = render(<StageProgress state={streamingState("format_conversion")} />);
    expect(container.querySelector(".stage-rail-progress")).toBeNull();
  });

  test("cancel button 은 StageProgress 안에 존재하지 않음", () => {
    render(<StageProgress state={streamingState("retrieving")} />);
    expect(screen.queryByTestId("stage-cancel-button")).toBeNull();
  });

  test("item-drilldown 폐기", () => {
    render(<StageProgress state={streamingState("retrieving")} />);
    expect(screen.queryByTestId("item-drilldown")).toBeNull();
  });

  test("data-status 가 stage idx 기준으로 done/running/pending 분기", () => {
    render(<StageProgress state={streamingState("retrieving")} />);
    expect(screen.getByTestId("stage-row-parsing")).toHaveAttribute("data-status", "done");
    expect(screen.getByTestId("stage-row-extracting")).toHaveAttribute("data-status", "done");
    expect(screen.getByTestId("stage-row-classifying")).toHaveAttribute("data-status", "done");
    expect(screen.getByTestId("stage-row-retrieving")).toHaveAttribute("data-status", "running");
    expect(screen.getByTestId("stage-row-comparing")).toHaveAttribute("data-status", "pending");
    expect(screen.getByTestId("stage-row-assembling")).toHaveAttribute("data-status", "pending");
  });

  test("step-cell.active 클래스는 running stage 에만 부여", () => {
    render(<StageProgress state={streamingState("comparing")} />);
    const running = screen.getByTestId("stage-row-comparing");
    expect(running.className).toContain("active");
    const done = screen.getByTestId("stage-row-parsing");
    expect(done.className).not.toContain("active");
    expect(done.className).toContain("done");
    const pending = screen.getByTestId("stage-row-assembling");
    expect(pending.className).not.toContain("active");
    expect(pending.className).toContain("pending");
  });

  test("SHORT_LABEL 텍스트가 노출", () => {
    render(<StageProgress state={streamingState("retrieving")} />);
    expect(screen.getByText("parsing")).toBeInTheDocument();
    expect(screen.getByText("extract")).toBeInTheDocument();
    expect(screen.getByText("classify")).toBeInTheDocument();
    expect(screen.getByText("retrieve")).toBeInTheDocument();
    expect(screen.getByText("comparing")).toBeInTheDocument();
    expect(screen.getByText("assemble")).toBeInTheDocument();
  });
});
