import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PipelineSteps } from "../PipelineSteps";

describe("PipelineSteps", () => {
  it("children 을 그대로 렌더", () => {
    render(
      <PipelineSteps>
        <div data-testid="child-a" />
        <div data-testid="child-b" />
      </PipelineSteps>,
    );
    expect(screen.getByTestId("child-a")).toBeInTheDocument();
    expect(screen.getByTestId("child-b")).toBeInTheDocument();
  });

  it("컨테이너 testid = product-pipeline", () => {
    render(
      <PipelineSteps>
        <div />
      </PipelineSteps>,
    );
    expect(screen.getByTestId("product-pipeline")).toBeInTheDocument();
  });
});
