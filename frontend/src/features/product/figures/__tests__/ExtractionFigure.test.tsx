import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ExtractionFigure } from "../ExtractionFigure";

describe("ExtractionFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<ExtractionFigure />);
    expect(screen.getByTestId("figure-extraction")).toBeInTheDocument();
  });

  it("Information Extract 라벨 노출", () => {
    render(<ExtractionFigure />);
    expect(screen.getByText(/Information Extract/)).toBeInTheDocument();
  });

  it("개인정보 보호 알림 박스 노출", () => {
    render(<ExtractionFigure />);
    expect(
      screen.getByText(/개인정보 5건을 가린 뒤 분석을 진행합니다/),
    ).toBeInTheDocument();
  });

  it("PII chip 3개 노출", () => {
    render(<ExtractionFigure />);
    expect(screen.getByText("이름 2")).toBeInTheDocument();
    expect(screen.getByText("주소 1")).toBeInTheDocument();
    expect(screen.getByText("연락처 2")).toBeInTheDocument();
  });

  it("표준근로계약 도메인 6 필드 노출", () => {
    render(<ExtractionFigure />);
    expect(screen.getByText("계약 종류")).toBeInTheDocument();
    expect(screen.getByText("표준근로계약")).toBeInTheDocument();
    expect(screen.getByText("근무 시작일")).toBeInTheDocument();
    expect(screen.getByText("사용자")).toBeInTheDocument();
    expect(screen.getByText("근로자")).toBeInTheDocument();
    expect(screen.getByText("근무 장소")).toBeInTheDocument();
    expect(screen.getByText(/추출 중/)).toBeInTheDocument();
  });
});
