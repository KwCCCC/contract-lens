import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AnalyzeLoopFigure } from "../AnalyzeLoopFigure";

describe("AnalyzeLoopFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<AnalyzeLoopFigure />);
    expect(screen.getByTestId("figure-analyze-loop")).toBeInTheDocument();
  });

  it("agentic loop 핵심 문구 노출", () => {
    render(<AnalyzeLoopFigure />);
    expect(
      screen.getByText(/4개 에이전트가 조항을 함께 검토합니다/),
    ).toBeInTheDocument();
  });
});
