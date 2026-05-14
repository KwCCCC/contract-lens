import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { beforeEach, describe, expect, test, vi } from "vitest";

import { ProblemError } from "@/api/problem";
import type { components } from "@/api/openapi";

import { ReportPage } from "../ReportPage";

type ReportResponse = components["schemas"]["ReportResponse"];

const useReportMock = vi.fn();

vi.mock("@/api/queries", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/api/queries")>();
  return {
    ...actual,
    useReport: (id: string) => useReportMock(id),
  };
});

function wrap(initialPath: string) {
  return function Wrapped({ children }: { children: ReactNode }) {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const router = createMemoryRouter(
      [{ path: "/report/:reportId", element: children }],
      { initialEntries: [initialPath] },
    );
    return (
      <QueryClientProvider client={qc}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    );
  };
}

function makeReport(overrides: Partial<ReportResponse> = {}): ReportResponse {
  return {
    id: "r1",
    created_at: "2026-05-13T00:00:00Z",
    original_filename: "임대차계약서.pdf",
    clauses: [
      {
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
        },
        paragraphs: [{ text: "본문", marks: [] }],
      },
    ],
    risk_summary: {
      total_clauses: 1,
      red_count: 1,
      amber_count: 0,
      green_count: 0,
      score: 0.5,
      level: "medium",
      lawyer_cta: false,
    },
    ...overrides,
  } as ReportResponse;
}

describe("ReportPage", () => {
  beforeEach(() => {
    useReportMock.mockReset();
  });

  test("isLoading → ReportPageSkeleton 표시", () => {
    useReportMock.mockReturnValue({
      data: undefined,
      isLoading: true,
      error: null,
    });
    render(<ReportPage />, { wrapper: wrap("/report/r1") });
    expect(screen.getByTestId("page-report-skeleton")).toBeInTheDocument();
  });

  test("data 정상 → ReportLayout (clause-viewer) 표시", () => {
    useReportMock.mockReturnValue({
      data: makeReport(),
      isLoading: false,
      error: null,
    });
    render(<ReportPage />, { wrapper: wrap("/report/r1") });
    expect(screen.getByTestId("clause-viewer")).toBeInTheDocument();
  });

  test("data.clauses=[] + risk_summary.total_clauses=0 → InlineReportError + analysis_no_clauses 분기", () => {
    useReportMock.mockReturnValue({
      data: makeReport({
        clauses: [],
        risk_summary: {
          total_clauses: 0,
          red_count: 0,
          amber_count: 0,
          green_count: 0,
          score: 0,
          level: "low",
          lawyer_cta: false,
        },
      }),
      isLoading: false,
      error: null,
    });
    render(<ReportPage />, { wrapper: wrap("/report/r1") });
    expect(screen.getByTestId("inline-report-error").textContent).toMatch(
      /분석 가능한 조항을 찾지 못했/,
    );
  });

  test("data.clauses=[] + risk_summary.total_clauses>0 → ReportLayout (KPI V5 green 표시)", () => {
    useReportMock.mockReturnValue({
      data: makeReport({
        clauses: [],
        risk_summary: {
          total_clauses: 8,
          red_count: 0,
          amber_count: 0,
          green_count: 8,
          score: 1,
          level: "low",
          lawyer_cta: false,
        },
      }),
      isLoading: false,
      error: null,
    });
    render(<ReportPage />, { wrapper: wrap("/report/r1") });
    expect(screen.getByTestId("report-layout")).toBeInTheDocument();
    expect(screen.getByTestId("risk-summary-line")).toHaveAttribute(
      "data-mode",
      "green",
    );
  });

  test("error 404 → InlineReportError + '리포트를 찾을 수 없습니다'", () => {
    const err = new ProblemError({
      type: "about:blank",
      title: "Not Found",
      status: 404,
      code: "not_found",
    });
    useReportMock.mockReturnValue({
      data: undefined,
      isLoading: false,
      error: err,
    });
    render(<ReportPage />, { wrapper: wrap("/report/r1") });
    expect(screen.getByTestId("inline-report-error").textContent).toMatch(
      /리포트를 찾을 수 없습니다/,
    );
  });

  test("error 410 → InlineReportError + '리포트가 만료되었습니다'", () => {
    const err = new ProblemError({
      type: "about:blank",
      title: "분석 결과가 만료되었습니다.",
      status: 410,
      code: "gone",
    });
    useReportMock.mockReturnValue({
      data: undefined,
      isLoading: false,
      error: err,
    });
    render(<ReportPage />, { wrapper: wrap("/report/r1") });
    expect(screen.getByTestId("inline-report-error").textContent).toMatch(
      /리포트가 만료되었습니다/,
    );
  });
});
