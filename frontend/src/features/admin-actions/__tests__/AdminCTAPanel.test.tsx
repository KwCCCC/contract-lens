import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, test, vi } from "vitest";

import { AdminCTAPanel } from "../AdminCTAPanel";

const baseReport = (overrides: any = {}) => ({
  id: "r-1",
  created_at: "2026-05-14T00:00:00Z",
  risk_summary: {
    level: "high",
    total_clauses: 5,
    red_count: 1,
    amber_count: 2,
    green_count: 2,
    score: 16,
  },
  clauses: [],
  ...overrides,
});

const wageClause = {
  id: "c1",
  clause_order: 1,
  page: 1,
  dimension_keys: ["wage_weekly_rest"],
  severity: "red",
  summary: "",
  source_text: "",
  paragraphs: [],
  commentary_text: "",
  comparisons: {} as any,
  metadata: { has_table: false, has_stamp: false, has_handwriting: false },
};

describe("AdminCTAPanel", () => {
  test("renders when 체불 dimension >= 1", () => {
    const report = baseReport({ clauses: [wageClause] });
    render(<AdminCTAPanel report={report as any} onOpenPayment={() => {}} />);
    expect(screen.getByTestId("admin-cta-panel")).toBeInTheDocument();
    expect(screen.getByText(/임금체불 의심/)).toBeInTheDocument();
  });

  test("returns null when 체불 dimension == 0", () => {
    const report = baseReport({
      clauses: [
        {
          ...wageClause,
          dimension_keys: ["dismissal"],
        },
      ],
    });
    const { container } = render(
      <AdminCTAPanel report={report as any} onOpenPayment={() => {}} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  test("clicking CTA calls onOpenPayment", () => {
    const onOpen = vi.fn();
    const report = baseReport({ clauses: [wageClause] });
    render(<AdminCTAPanel report={report as any} onOpenPayment={onOpen} />);
    fireEvent.click(screen.getByRole("button", { name: /패키지 받기/ }));
    expect(onOpen).toHaveBeenCalled();
  });
});
