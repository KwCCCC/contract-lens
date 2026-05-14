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

const clause = (severity: ClauseCard["severity"]): ClauseCard => ({
  id: "c1",
  clause_order: 1,
  page: 1,
  dimension_keys: ["dismissal"],
  severity,
  summary: "",
  source_text: "",
  paragraphs: [],
  commentary_text: "",
  comparisons: emptyComparisons,
  metadata: { has_table: false, has_stamp: false, has_handwriting: false },
});

const baseReport = (
  overrides: Partial<ReportResponse> = {},
): ReportResponse => ({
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

describe("AdminCTAPanel", () => {
  test("renders when non-green 조항 >= 1", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    expect(screen.getByTestId("admin-cta-panel")).toBeInTheDocument();
  });

  test("returns null when 모든 조항 green", () => {
    const { container } = render(
      <AdminCTAPanel report={baseReport({ clauses: [clause("green")] })} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  test("returns null when clauses empty", () => {
    const { container } = render(
      <AdminCTAPanel report={baseReport({ clauses: [] })} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  test("계약 후 처리 — 시정 요구 내용증명 + 9,900원", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    expect(screen.getByText("시정 요구 내용증명 만들기")).toBeInTheDocument();
    expect(screen.getByTestId("admin-cta-price").textContent).toContain(
      "9,900",
    );
  });

  test("위험 N건 카운트가 eyebrow 에 표시", () => {
    const report = baseReport({
      clauses: [clause("red"), clause("amber"), clause("green")],
    });
    render(<AdminCTAPanel report={report} />);
    expect(screen.getByText(/위험 조항 2건/)).toBeInTheDocument();
  });

  test("메인 CTA 는 준비 중 — disabled", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    expect(
      screen.getByRole("button", { name: /빈칸 채우고 문서 받기/ }),
    ).toBeDisabled();
  });

  test("전/후 토글 버튼이 더 이상 렌더되지 않음", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    expect(
      screen.queryByRole("button", { name: /계약 전/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /계약 후/ }),
    ).not.toBeInTheDocument();
  });
});
