import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DocumentParseFigure } from "../DocumentParseFigure";

describe("DocumentParseFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<DocumentParseFigure />);
    expect(screen.getByTestId("figure-document-parse")).toBeInTheDocument();
  });

  it("Document Parse 라벨 + subtrail 수치 노출", () => {
    render(<DocumentParseFigure />);
    expect(screen.getByText(/Document Parse/)).toBeInTheDocument();
    expect(screen.getByText(/조항 경계 분할/)).toBeInTheDocument();
  });
});
