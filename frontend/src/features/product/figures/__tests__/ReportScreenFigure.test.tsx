import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ReportScreenFigure } from "../ReportScreenFigure";

describe("ReportScreenFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<ReportScreenFigure />);
    expect(screen.getByTestId("figure-report-screen")).toBeInTheDocument();
  });

  it("비교 리포트 제목 + 4단 비교 컬럼 노출", () => {
    render(<ReportScreenFigure />);
    expect(
      screen.getByText(/상가 임대차계약서 · 비교 리포트/),
    ).toBeInTheDocument();
    expect(screen.getAllByText("내 계약서")).toHaveLength(2);
  });
});
