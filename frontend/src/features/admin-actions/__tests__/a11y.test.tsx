import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, test } from "vitest";

import type { components } from "@/api/openapi";
import { AdminCTAPanel } from "../AdminCTAPanel";
import { ChatbotPanel } from "../ChatbotPanel";
import { PaymentModal } from "../PaymentModal";

type ClauseCard = components["schemas"]["ClauseCard"];
type ReportResponse = components["schemas"]["ReportResponse"];

const emptyComparisons: ClauseCard["comparisons"] = {
  precedent: { relevant: false },
  standard: { relevant: false },
  stat: { relevant: false },
};

const wageClause: ClauseCard = {
  id: "c1",
  clause_order: 1,
  page: 1,
  dimension_keys: ["wage_weekly_rest"],
  severity: "red",
  summary: "",
  source_text: "",
  paragraphs: [],
  commentary_text: "",
  comparisons: emptyComparisons,
  metadata: { has_table: false, has_stamp: false, has_handwriting: false },
};

const baseReport = (clauses: ClauseCard[] = []): ReportResponse => ({
  id: "r",
  created_at: "2026-05-14T00:00:00Z",
  risk_summary: {
    level: "high",
    total_clauses: clauses.length,
    red_count: 0,
    amber_count: 0,
    green_count: 0,
    score: 0,
  },
  clauses,
});

describe("a11y — AdminCTAPanel", () => {
  test("CTA 버튼은 accessible name 을 가진다", () => {
    render(
      <AdminCTAPanel report={baseReport([wageClause])} onOpenPayment={() => {}} />,
    );
    const btn = screen.getByRole("button", { name: /패키지 받기/ });
    expect(btn).toHaveAccessibleName();
  });
});

describe("a11y — PaymentModal", () => {
  test("role='dialog' + aria-modal + aria-labelledby", () => {
    render(
      <MemoryRouter>
        <PaymentModal open={true} onClose={() => {}} />
      </MemoryRouter>,
    );
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toHaveAttribute("aria-labelledby");
    const titleId = dialog.getAttribute("aria-labelledby")!;
    expect(document.getElementById(titleId)).toBeInTheDocument();
  });

  test("confirm + cancel 두 버튼 모두 keyboard reachable", () => {
    render(
      <MemoryRouter>
        <PaymentModal open={true} onClose={() => {}} />
      </MemoryRouter>,
    );
    const confirm = screen.getByRole("button", { name: /패키지 받기.*9,900/ });
    const cancel = screen.getByRole("button", { name: /나중에/ });
    expect(confirm.tabIndex).toBeGreaterThanOrEqual(0);
    expect(cancel.tabIndex).toBeGreaterThanOrEqual(0);
  });
});

describe("a11y — ChatbotPanel", () => {
  test("input + 보내기 버튼 모두 accessible", () => {
    render(<ChatbotPanel packageToken="abc" />);
    expect(
      screen.getByPlaceholderText(/질문을 입력|한도 도달/),
    ).toBeInTheDocument();
    const btn = screen.getByRole("button", { name: /보내기/ });
    expect(btn).toHaveAccessibleName();
  });
});
