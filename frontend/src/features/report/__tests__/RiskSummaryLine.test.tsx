import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import type { components } from "@/api/openapi";

import { LawyerCTAPanel } from "../LawyerCTAPanel";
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
    lawyer_cta: true,
    ...overrides,
  };
}

describe("RiskSummaryLine", () => {
  test("'12' / '조항 검토' / '위반 3' / '부합 9' textContent 표시", () => {
    render(<RiskSummaryLine summary={summary()} />);
    const line = screen.getByTestId("risk-summary-line").textContent ?? "";
    expect(line).toMatch(/12/);
    expect(line).toMatch(/조항 검토/);
    expect(line).toMatch(/위반 3/);
    expect(line).toMatch(/부합 9/);
  });

  test("red+amber=0 → '위반 0' 표시", () => {
    render(
      <RiskSummaryLine summary={summary({ red_count: 0, amber_count: 0, green_count: 5, total_clauses: 5 })} />,
    );
    expect(screen.getByTestId("risk-summary-line").textContent).toMatch(/위반 0/);
  });
});

describe("LawyerCTAPanel", () => {
  test("lawyer_cta=true → '변협 변호사 검색' link (.or.kr) 표시", () => {
    render(<LawyerCTAPanel riskSummary={summary({ lawyer_cta: true })} />);
    const link = screen.getByTestId("lawyer-cta-link") as HTMLAnchorElement;
    expect(link).toHaveAttribute("href", "https://www.koreanbar.or.kr/");
    expect(link).toHaveAttribute("target", "_blank");
    expect(link.getAttribute("rel") ?? "").toMatch(/noopener/);
    expect(link.getAttribute("rel") ?? "").toMatch(/noreferrer/);
    expect(link.textContent).toMatch(/변협/);
  });

  test("lawyer_cta=false → panel 미렌더", () => {
    const { container } = render(
      <LawyerCTAPanel riskSummary={summary({ lawyer_cta: false })} />,
    );
    expect(container.firstChild).toBeNull();
  });

  test("lawyer_cta=true 이지만 red+amber=0 → 여전히 panel 표시 (gating 은 lawyer_cta 만)", () => {
    render(
      <LawyerCTAPanel
        riskSummary={summary({
          lawyer_cta: true,
          red_count: 0,
          amber_count: 0,
          green_count: 5,
          total_clauses: 5,
        })}
      />,
    );
    expect(screen.getByTestId("lawyer-cta-panel")).toBeInTheDocument();
    expect(screen.getByTestId("lawyer-cta-panel").textContent).toMatch(
      /위험 조항 0건/,
    );
  });
});
