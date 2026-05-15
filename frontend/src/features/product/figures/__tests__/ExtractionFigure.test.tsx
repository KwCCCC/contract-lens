import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ExtractionFigure } from "../ExtractionFigure";

describe("ExtractionFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<ExtractionFigure />);
    expect(screen.getByTestId("figure-extraction")).toBeInTheDocument();
  });

  it("Information Extract 라벨 + 개인정보 보호 문구 노출", () => {
    render(<ExtractionFigure />);
    expect(screen.getByText(/Information Extract/)).toBeInTheDocument();
    expect(
      screen.getByText(/개인정보 5건을 가린 뒤 분석을 진행합니다/),
    ).toBeInTheDocument();
  });
});
