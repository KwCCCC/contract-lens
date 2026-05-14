import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ProductFooter } from "../ProductFooter";

describe("ProductFooter", () => {
  it("브랜드 라인 렌더", () => {
    render(<ProductFooter />);
    expect(
      screen.getByText(/연고전 AI 해커톤 Business Track/),
    ).toBeInTheDocument();
  });

  it("위탁 고지 라인 렌더", () => {
    render(<ProductFooter />);
    expect(screen.getByText(/Upstage AI · 자동 폐기/)).toBeInTheDocument();
  });

  it("변호사법 §109 면책 문구 렌더", () => {
    render(<ProductFooter />);
    expect(
      screen.getByText(/본 서비스는 비교 사실만 제공합니다/),
    ).toBeInTheDocument();
  });

  it("3개 라인 모두 .reveal class", () => {
    render(<ProductFooter />);
    const lines = [
      screen.getByText(/계약돋보기/).closest("[data-reveal]"),
      screen.getByText(/Upstage AI/).closest("[data-reveal]"),
      screen.getByText(/본 서비스는 비교 사실/).closest("[data-reveal]"),
    ];
    for (const l of lines) {
      expect(l).not.toBeNull();
      expect(l?.className).toContain("reveal");
    }
  });
});
