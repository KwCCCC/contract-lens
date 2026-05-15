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

  it("side=left 면 텍스트 블록이 figure 블록보다 앞에 위치", () => {
    renderStep("left");
    const txt = screen.getByRole("heading", { name: "표준·판례 대조" });
    const fig = screen.getByTestId("stub-figure");
    expect(
      txt.compareDocumentPosition(fig) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it("side=right 면 figure 블록이 텍스트 블록보다 앞에 위치", () => {
    renderStep("right");
    const txt = screen.getByRole("heading", { name: "표준·판례 대조" });
    const fig = screen.getByTestId("stub-figure");
    expect(
      fig.compareDocumentPosition(txt) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it("step wrapper 가 .reveal class", () => {
    renderStep("left");
    expect(
      screen.getByTestId("pipeline-step-3").className,
    ).toContain("reveal");
  });
});
