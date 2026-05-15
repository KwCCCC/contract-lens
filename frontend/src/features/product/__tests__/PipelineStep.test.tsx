import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PipelineStep } from "../PipelineStep";

function renderStep(side: "left" | "right") {
  return render(
    <PipelineStep
      n={3}
      side={side}
      badge="Solar Pro 3 · RAG"
      title="표준·판례 대조"
      body="네 개의 에이전트가 조항을 함께 검토합니다."
      figure={<div data-testid="stub-figure" />}
    />,
  );
}

describe("PipelineStep", () => {
  it("n / badge / title / body 렌더", () => {
    renderStep("left");
    expect(screen.getByText("3")).toBeInTheDocument();
    expect(screen.getByText("Solar Pro 3 · RAG")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "표준·판례 대조" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/조항을 함께 검토합니다/),
    ).toBeInTheDocument();
  });

  it("figure prop 노드를 렌더", () => {
    renderStep("left");
    expect(screen.getByTestId("stub-figure")).toBeInTheDocument();
  });

  it("step wrapper testid = pipeline-step-{n}", () => {
    renderStep("left");
    expect(screen.getByTestId("pipeline-step-3")).toBeInTheDocument();
  });

  it("mobile DOM 순서는 항상 텍스트 → figure (side 무관)", () => {
    renderStep("right");
    const txt = screen.getByRole("heading", { name: "표준·판례 대조" });
    const fig = screen.getByTestId("stub-figure");
    expect(
      txt.compareDocumentPosition(fig) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it("side=left 면 desktop 에서 텍스트는 sm:order-1, figure 는 sm:order-3", () => {
    renderStep("left");
    const txtWrap = screen.getByRole("heading", { name: "표준·판례 대조" })
      .parentElement as HTMLElement;
    const figWrap = screen.getByTestId("stub-figure")
      .parentElement as HTMLElement;
    expect(txtWrap.className).toContain("sm:order-1");
    expect(figWrap.className).toContain("sm:order-3");
  });

  it("side=right 면 desktop 에서 figure 가 sm:order-1, 텍스트가 sm:order-3", () => {
    renderStep("right");
    const txtWrap = screen.getByRole("heading", { name: "표준·판례 대조" })
      .parentElement as HTMLElement;
    const figWrap = screen.getByTestId("stub-figure")
      .parentElement as HTMLElement;
    expect(figWrap.className).toContain("sm:order-1");
    expect(txtWrap.className).toContain("sm:order-3");
  });

  it("step wrapper 가 .reveal class", () => {
    renderStep("left");
    expect(
      screen.getByTestId("pipeline-step-3").className,
    ).toContain("reveal");
  });
});
