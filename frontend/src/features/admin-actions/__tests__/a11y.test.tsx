import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import type { components } from "@/api/openapi";
import { AdminCTAPanel } from "../AdminCTAPanel";

type ClauseCard = components["schemas"]["ClauseCard"];
type ReportResponse = components["schemas"]["ReportResponse"];

const emptyComparisons: ClauseCard["comparisons"] = {
  precedent: { relevant: false },
  standard: { relevant: false },
  stat: { relevant: false },
};

const riskClause: ClauseCard = {
  id: "c1",
  clause_order: 1,
  page: 1,
  dimension_keys: ["dismissal"],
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
    render(<AdminCTAPanel report={baseReport([riskClause])} />);
    const btn = screen.getByRole("button", { name: /빈칸 채우고 문서 받기/ });
    expect(btn).toHaveAccessibleName();
  });
});
