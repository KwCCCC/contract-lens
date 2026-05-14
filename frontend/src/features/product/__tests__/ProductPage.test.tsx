import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { ProductPage } from "../ProductPage";

function renderPage() {
  return render(
    <MemoryRouter>
      <ProductPage />
    </MemoryRouter>,
  );
}

describe("ProductPage", () => {
  it("renders page wrapper testid", () => {
    renderPage();
    expect(screen.getByTestId("page-product")).toBeInTheDocument();
  });

  it("4개 섹션 모두 렌더 — 히어로 / 작동원리 인트로 / 스파인 / 푸터", () => {
    renderPage();
    expect(screen.getByTestId("product-hero")).toBeInTheDocument();
    expect(screen.getByTestId("product-pipeline-intro")).toBeInTheDocument();
    expect(screen.getByTestId("product-pipeline")).toBeInTheDocument();
    expect(screen.getByTestId("product-footer")).toBeInTheDocument();
  });

  it("4단계 step 이 1→4 순서로 렌더", () => {
    renderPage();
    for (const n of [1, 2, 3, 4]) {
      expect(screen.getByTestId(`pipeline-step-${n}`)).toBeInTheDocument();
    }
    const s1 = screen.getByTestId("pipeline-step-1");
    const s4 = screen.getByTestId("pipeline-step-4");
    expect(
      s1.compareDocumentPosition(s4) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it("figure 5종이 모두 배선됨", () => {
    renderPage();
    expect(screen.getByTestId("figure-analyze-loop")).toBeInTheDocument();
    expect(screen.getByTestId("figure-document-parse")).toBeInTheDocument();
    expect(screen.getByTestId("figure-extraction")).toBeInTheDocument();
    expect(screen.getByTestId("figure-analyze-screen")).toBeInTheDocument();
    expect(screen.getByTestId("figure-report-screen")).toBeInTheDocument();
  });

  it("섹션 순서 — 히어로 → 인트로 → 스파인 → 푸터", () => {
    renderPage();
    const hero = screen.getByTestId("product-hero");
    const intro = screen.getByTestId("product-pipeline-intro");
    const pipeline = screen.getByTestId("product-pipeline");
    const footer = screen.getByTestId("product-footer");
    expect(
      hero.compareDocumentPosition(intro) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(
      intro.compareDocumentPosition(pipeline) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(
      pipeline.compareDocumentPosition(footer) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });
});
