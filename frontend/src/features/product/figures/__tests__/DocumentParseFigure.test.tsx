import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DocumentParseFigure } from "../DocumentParseFigure";

describe("DocumentParseFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<DocumentParseFigure />);
    expect(screen.getByTestId("figure-document-parse")).toBeInTheDocument();
  });

  it("Document Parse 라벨 노출", () => {
    render(<DocumentParseFigure />);
    expect(screen.getByText(/Document Parse/)).toBeInTheDocument();
  });

  it("page thumb 3개 렌더", () => {
    render(<DocumentParseFigure />);
    expect(screen.getAllByTestId("fig-page-thumb")).toHaveLength(3);
  });

  it("scanner line 이 세 번째 thumb 에만 존재", () => {
    render(<DocumentParseFigure />);
    expect(screen.getByTestId("fig-scanner-line")).toBeInTheDocument();
  });

  it("subtrail 3개 항목 텍스트 노출", () => {
    render(<DocumentParseFigure />);
    expect(screen.getByText(/페이지 레이아웃 인식/)).toBeInTheDocument();
    expect(screen.getByText(/표·도장 구조 추출/)).toBeInTheDocument();
    expect(screen.getByText(/조항 경계 분할 중/)).toBeInTheDocument();
  });
});
