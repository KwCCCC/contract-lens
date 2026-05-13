import { render, screen } from "@testing-library/react";
import { describe, expect, test, vi } from "vitest";

import { STAGE_LABEL_FALLBACK } from "@/i18n/stage-labels";

import { StageProgress, type StageProgressState } from "../StageProgress";

function streamingState(
  stage: StageProgressState["stage"],
  overrides: Partial<Extract<StageProgressState, { status: "streaming" }>> = {},
): StageProgressState {
  return {
    status: "streaming",
    jobId: "job-1",
    stage,
    stageLabel: STAGE_LABEL_FALLBACK[stage],
    progress: [],
    itemsDone: null,
    itemsTotal: null,
    isCatchUpPending: false,
    cells: [],
    active_cell_index: null,
    prep_started_at: 0,
    prep_ended_at: null,
    prep_duration_ms: null,
    ...overrides,
  };
}

function tier1State(
  stage: StageProgressState["stage"],
  overrides: Partial<Extract<StageProgressState, { status: "tier1_fake" }>> = {},
): StageProgressState {
  return {
    status: "tier1_fake",
    jobId: "job-1",
    reportId: "r-1",
    reportInline: { report_id: "r-1", job_id: "job-1" },
    stage,
    stageLabel: STAGE_LABEL_FALLBACK[stage],
    progress: [],
    itemsDone: null,
    itemsTotal: null,
    fileName: "contract.pdf",
    completedAt: new Date(),
    ...overrides,
  };
}

describe("StageProgress", () => {
  test("9 stage row 모두 render", () => {
    render(<StageProgress state={streamingState("retrieving")} />);
    const rows = screen.getAllByTestId(/^stage-row-/);
    expect(rows).toHaveLength(9);
  });

  test("현재 stage 만 data-expanded='true', 이전/다음은 'false'", () => {
    render(<StageProgress state={streamingState("retrieving")} />);
    expect(screen.getByTestId("stage-row-retrieving")).toHaveAttribute(
      "data-expanded",
      "true",
    );
    expect(screen.getByTestId("stage-row-parsing")).toHaveAttribute(
      "data-expanded",
      "false",
    );
    expect(screen.getByTestId("stage-row-comparing")).toHaveAttribute(
      "data-expanded",
      "false",
    );
    expect(screen.getByTestId("stage-row-parsing")).toHaveAttribute(
      "data-status",
      "done",
    );
    expect(screen.getByTestId("stage-row-comparing")).toHaveAttribute(
      "data-status",
      "pending",
    );
  });

  test("tier1=true 시 Header 에 '이미 분석된 결과 확인 중' 표시", () => {
    render(<StageProgress state={tier1State("retrieving")} tier1/>);
    const matches = screen.getAllByText(/이미 분석된 결과 확인 중/);
    expect(matches.length).toBeGreaterThan(0);
  });

  test("tier1=true 시 cancel 버튼 미렌더 (위탁 라벨만)", () => {
    const onCancel = vi.fn();
    render(<StageProgress state={tier1State("retrieving")} onCancel={onCancel} tier1 />);
    expect(screen.queryByTestId("stage-cancel-button")).toBeNull();
    expect(
      screen.getByText("이미 분석된 결과 확인 중 (Upstage AI 미송신)"),
    ).toBeInTheDocument();
  });

  test("tier1=false 시 onCancel 제공되면 cancel 버튼 활성", () => {
    const onCancel = vi.fn();
    render(<StageProgress state={streamingState("retrieving")} onCancel={onCancel} />);
    const btn = screen.getByTestId("stage-cancel-button");
    expect(btn).toBeInTheDocument();
    expect(btn).not.toBeDisabled();
  });

  test("itemsDone/itemsTotal 표시", () => {
    render(
      <StageProgress
        state={streamingState("retrieving", { itemsDone: 3, itemsTotal: 10 })}
      />,
    );
    expect(screen.getByText("3/10")).toBeInTheDocument();
  });
});
