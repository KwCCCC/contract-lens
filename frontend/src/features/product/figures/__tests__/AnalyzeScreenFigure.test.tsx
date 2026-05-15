import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AnalyzeScreenFigure } from "../AnalyzeScreenFigure";

describe("AnalyzeScreenFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<AnalyzeScreenFigure />);
    expect(screen.getByTestId("figure-analyze-screen")).toBeInTheDocument();
  });

  it("loop 대화 피드 + 검증 단계 문구 노출", () => {
    render(<AnalyzeScreenFigure />);
    expect(screen.getByText(/표준·판례 대조/)).toBeInTheDocument();
    expect(screen.getByText(/검증 · 분석 내용 검증 에이전트/)).toBeInTheDocument();
  });
});
