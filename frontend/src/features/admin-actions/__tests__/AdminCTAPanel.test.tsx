import { fireEvent, render, screen } from "@testing-library/react";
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

  test("기본 분기 = 계약 전 — 조항 수정 요청서 + 5,000원", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    expect(screen.getByText("조항 수정 요청서 만들기")).toBeInTheDocument();
    expect(screen.getByTestId("admin-cta-price").textContent).toContain(
      "5,000",
    );
  });

  test("토글 → 계약 후 — 시정 요구 내용증명 + 9,900원", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    fireEvent.click(screen.getByRole("button", { name: /네 — 계약 후/ }));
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

  test("browse '계약 후 처리 보기' 클릭 시 분기 전환", () => {
    render(<AdminCTAPanel report={baseReport({ clauses: [clause("red")] })} />);
    expect(screen.getByText("조항 수정 요청서 만들기")).toBeInTheDocument();
    fireEvent.click(
      screen.getByRole("button", { name: /계약 후 처리 보기/ }),
    );
    expect(screen.getByText("시정 요구 내용증명 만들기")).toBeInTheDocument();
  });
});
