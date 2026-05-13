import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import type { components } from "@/api/openapi";

import { RiskSummaryLine } from "../RiskSummaryLine";

type RiskSummary = components["schemas"]["RiskSummary"];

function summary(overrides: Partial<RiskSummary> = {}): RiskSummary {
  return {
    total_clauses: 12,
    red_count: 1,
    amber_count: 2,
    green_count: 9,
    score: 0.7,
    level: "medium",
    ...overrides,
  };
}

describe("RiskSummaryLine", () => {
  test("red>0 → 위반 N건 lead (큰 숫자 + '위반 의심 조항' 라벨)", () => {
    render(
      <RiskSummaryLine
        summary={summary({ red_count: 5, amber_count: 8, green_count: 5, total_clauses: 35 })}
      />,
    );
    const root = screen.getByTestId("risk-summary-line");
    expect(root).toHaveAttribute("data-mode", "red");
    expect(root.textContent).toMatch(/5/);
    expect(root.textContent).toMatch(/위반 의심 조항/);
    expect(root.textContent).toMatch(/전체 35개 조항 중/);
    expect(root.textContent).toMatch(/8/);
    expect(root.textContent).toMatch(/검토 권장/);
    expect(root.textContent).toMatch(/표준 부합/);
  });

  test("red=0 && amber>0 → amber 핵심 swap ('검토 권장 조항' lead)", () => {
    render(
      <RiskSummaryLine
        summary={summary({ red_count: 0, amber_count: 8, green_count: 5, total_clauses: 35 })}
      />,
    );
    const root = screen.getByTestId("risk-summary-line");
    expect(root).toHaveAttribute("data-mode", "amber");
    expect(root.textContent).toMatch(/검토 권장 조항/);
    expect(root.textContent).toMatch(/위반 의심은 없/);
  });

  test("red=0 && amber=0 → green '표준에 부합하는 계약' lead", () => {
    render(
      <RiskSummaryLine
        summary={summary({ red_count: 0, amber_count: 0, green_count: 5, total_clauses: 5 })}
      />,
    );
    const root = screen.getByTestId("risk-summary-line");
    expect(root).toHaveAttribute("data-mode", "green");
    expect(root.textContent).toMatch(/표준에 부합하는 계약/);
  });
});
