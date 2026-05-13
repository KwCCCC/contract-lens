import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, test, vi } from "vitest";

import type { components } from "@/api/openapi";
import type { AnalyzeState } from "@/features/analyze/state";

import { ReportInlineWithOptIn } from "../ReportInlineWithOptIn";
import { ReportLayout } from "../ReportLayout";

type ReportResponse = components["schemas"]["ReportResponse"];
type ClauseCard = components["schemas"]["ClauseCard"];

function clause(overrides: Partial<ClauseCard> = {}): ClauseCard {
  return {
    id: "c1",
    clause_order: 1,
    page: 1,
    severity: "red",
    summary: "조항 요약",
    source_text: "본문",
    commentary_text: "",
    dimension_keys: [],
    metadata: { has_handwriting: false, has_stamp: false, has_table: false },
    comparisons: {
      precedent: { relevant: false },
      standard: { relevant: false },
      stat: { relevant: false },
    } as ClauseCard["comparisons"],
    paragraphs: [{ text: "본문", marks: [] }],
    ...overrides,
  } as ClauseCard;
}

function makeReport(overrides: Partial<ReportResponse> = {}): ReportResponse {
  return {
    id: "r1",
    created_at: "2026-05-13T00:00:00Z",
    contract_type_label: "근로계약서",
    clauses: [clause({ id: "c1" })],
    risk_summary: {
      total_clauses: 12,
      red_count: 1,
      amber_count: 2,
      green_count: 9,
      score: 0.7,
      level: "medium",
      lawyer_cta: true,
    },
    ...overrides,
  } as ReportResponse;
}

describe("ReportLayout", () => {
  test("sticky aside + clause-viewer + risk-list mount", () => {
    render(<ReportLayout report={makeReport()} />);
    expect(screen.getByTestId("clause-viewer-sticky").className).toMatch(/sticky/);
    expect(screen.getByTestId("clause-viewer")).toBeInTheDocument();
    expect(screen.getByTestId("risk-list")).toBeInTheDocument();
  });

  test("RiskSummaryLine 의 '조항 검토' textContent 표시", () => {
    render(<ReportLayout report={makeReport()} />);
    expect(screen.getByTestId("hero-summary").textContent).toMatch(
      /조항 검토/,
    );
  });

  test("contract_type_label null → '계약서 분석 결과' fallback", () => {
    render(<ReportLayout report={makeReport({ contract_type_label: null })} />);
    expect(screen.getByTestId("hero-summary").textContent).toMatch(
      /계약서 분석 결과/,
    );
  });

  test("clauses=[] 안전 (mount 완료, page-indicator '1 / 1' 표시)", () => {
    render(<ReportLayout report={makeReport({ clauses: [] })} />);
    expect(screen.getByTestId("page-indicator").textContent).toMatch(/1 \/ 1/);
  });
});

describe("ReportInlineWithOptIn", () => {
  test("ReportLayout + OptInModal 둘 다 mount + 저장 버튼 클릭 시 onAnswer(true)", () => {
    const state = {
      status: "opt_in_pending",
      jobId: "j-1",
      reportInline: makeReport() as unknown,
      fileName: "contract.pdf",
      completedAt: new Date("2026-05-13T00:00:00Z"),
    } as unknown as Extract<AnalyzeState, { status: "opt_in_pending" }>;
    const onAnswer = vi.fn();
    render(
      <ReportInlineWithOptIn state={state} onAnswer={onAnswer} pending={false} />,
    );
    expect(screen.getByTestId("report-layout")).toBeInTheDocument();
    const saveBtn = screen.getByRole("button", { name: /저장하고 보기/ });
    fireEvent.click(saveBtn);
    expect(onAnswer).toHaveBeenCalledWith(true);
  });

  test("ReportInlineWithOptIn: 저장 안 함 클릭 시 onAnswer(false)", () => {
    const state = {
      status: "opt_in_pending",
      jobId: "j-1",
      reportInline: makeReport() as unknown,
      fileName: "contract.pdf",
      completedAt: new Date("2026-05-13T00:00:00Z"),
    } as unknown as Extract<AnalyzeState, { status: "opt_in_pending" }>;
    const onAnswer = vi.fn();
    render(
      <ReportInlineWithOptIn state={state} onAnswer={onAnswer} pending={false} />,
    );
    const declineBtn = screen.getByRole("button", { name: /저장 안 함/ });
    fireEvent.click(declineBtn);
    expect(onAnswer).toHaveBeenCalledWith(false);
  });
});
