import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AnalyzeScreenFigure } from "../AnalyzeScreenFigure";

describe("AnalyzeScreenFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<AnalyzeScreenFigure />);
    expect(screen.getByTestId("figure-analyze-screen")).toBeInTheDocument();
  });

  it("헤더 + 조항 카운터 노출", () => {
    render(<AnalyzeScreenFigure />);
    expect(screen.getByText(/표준계약서·판례 대조/)).toBeInTheDocument();
    expect(screen.getByText(/1 \/ 3 조항/)).toBeInTheDocument();
  });

  it("3 섹션 라벨 노출", () => {
    render(<AnalyzeScreenFigure />);
    expect(screen.getByText("완료")).toBeInTheDocument();
    expect(screen.getByText(/검토 중/)).toBeInTheDocument();
    expect(screen.getByText("대기")).toBeInTheDocument();
  });

  it("완료 행 노출", () => {
    render(<AnalyzeScreenFigure />);
    expect(screen.getByText(/제3조 보증금/)).toBeInTheDocument();
    expect(screen.getByText(/검토 완료/)).toBeInTheDocument();
  });

  it("검토 중 조항 + agent_message 노출", () => {
    render(<AnalyzeScreenFigure />);
    expect(screen.getByText(/제4조 위약금/)).toBeInTheDocument();
    expect(screen.getByText(/위약금 비율이 통상 범위를 상회합니다/)).toBeInTheDocument();
  });

  it("대기 중 텍스트 노출", () => {
    render(<AnalyzeScreenFigure />);
    expect(screen.getByText(/대기 중/)).toBeInTheDocument();
  });
});
