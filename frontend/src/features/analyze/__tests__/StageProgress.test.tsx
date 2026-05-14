import { render, screen } from "@testing-library/react";
import { describe, expect, test, vi } from "vitest";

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
  test("dot rail = 6 displayed stage, prep stages 는 chip 으로 통합", () => {
    render(<StageProgress state={streamingState("retrieving")} />);
    const rows = screen.getAllByTestId(/^stage-row-/);
    expect(rows).toHaveLength(6);
    expect(screen.queryByTestId("stage-row-queued")).toBeNull();
    expect(screen.queryByTestId("stage-row-format_conversion")).toBeNull();
    expect(screen.queryByTestId("stage-row-validate_post_conversion")).toBeNull();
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

  test("prep stage 의 stage-row-* 식별자는 미렌더", () => {
    render(<StageProgress state={streamingState("format_conversion")} />);
    expect(screen.queryByTestId("stage-row-queued")).toBeNull();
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
