import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { beforeEach, describe, expect, test, vi } from "vitest";

vi.mock("../ComparingDeluxe", () => ({
  ComparingDeluxe: () => <div data-testid="mock-deluxe" />,
}));

import { AnalyzePage } from "@/features/analyze/AnalyzePage";
import type { AnalyzeState } from "@/features/analyze/state";

const useAnalyzeMock = vi.fn();

vi.mock("@/features/analyze/useAnalyze", () => ({
  useAnalyze: () => useAnalyzeMock(),
}));

vi.mock("react-router-dom", async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-router-dom")>();
  return {
    ...actual,
    useBlocker: () => ({
      state: "unblocked",
      proceed: () => {},
      reset: () => {},
      location: undefined,
    }),
  };
});

vi.mock("@/features/analyze/useTierOneFakeStream", () => ({
  useTierOneFakeStream: () => {},
}));

function wrap(initialPath: string) {
  return function Wrapped({ children }: { children: ReactNode }) {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const router = createMemoryRouter(
      [
        { path: "/", element: <div data-testid="root-page">landing</div> },
        { path: "/analyze/:jobId", element: children },
        {
          path: "/report/:reportId",
          element: <div data-testid="root-report">report</div>,
        },
      ],
      { initialEntries: [initialPath] },
    );
    return (
      <QueryClientProvider client={qc}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    );
  };
}

function dummyReport(): unknown {
  return {
    id: "r1",
    created_at: "2026-05-13T00:00:00Z",
    original_filename: "임대차계약서.pdf",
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
  };
}

function setState(state: AnalyzeState, extras: Partial<{ isOptInSubmitting: boolean }> = {}) {
  useAnalyzeMock.mockReturnValue({
    state,
    dispatch: vi.fn(),
    cancel: vi.fn(),
    optIn: vi.fn(),
    isOptInSubmitting: extras.isOptInSubmitting ?? false,
  });
}

describe("AnalyzePage state 분기", () => {
  beforeEach(() => {
    useAnalyzeMock.mockReset();
  });

  test("streaming 단계에서 page-head 우측에 cancel btn 노출", () => {
    setState({
      status: "streaming",
      jobId: "job-abc",
      stage: "parsing",
      stageLabel: "표·조항 구조 인식 중",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      isCatchUpPending: false,
      cells: [],
      active_cell_index: null,
      prep_started_at: 0,
      prep_ended_at: null,
      prep_duration_ms: null,
    });
    render(<AnalyzePage />, { wrapper: wrap("/analyze/job-abc") });
    expect(screen.getByTestId("page-analyze")).toBeInTheDocument();
    expect(screen.getByTestId("page-head")).toBeInTheDocument();
    const btn = screen.getByTestId("stage-cancel-button");
    expect(btn).toBeInTheDocument();
    expect(btn.closest('[data-testid="page-head"]')).toBeTruthy();
    expect(btn).not.toBeDisabled();
  });

  test("tier1_fake 상태에서 cancel btn 미렌더", () => {
    setState({
      status: "tier1_fake",
      jobId: "job-abc",
      reportId: "r1",
      reportInline: dummyReport() as Parameters<typeof setState>[0] extends { reportInline: infer R } ? R : never,
      stage: "parsing",
      stageLabel: "표·조항 구조 인식 중",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      fileName: "contract.pdf",
      completedAt: new Date("2026-05-13T00:00:00Z"),
    });
    render(<AnalyzePage />, { wrapper: wrap("/analyze/job-abc") });
    expect(screen.getByTestId("page-analyze")).toBeInTheDocument();
    expect(screen.getByTestId("page-head")).toBeInTheDocument();
    expect(screen.queryByTestId("stage-cancel-button")).toBeNull();
  });

  test("cancel_requested 단계에서 cancel btn 의 disabled + '취소 중...'", () => {
    setState({
      status: "cancel_requested",
      jobId: "job-abc",
      stage: "parsing",
      stageLabel: "표·조항 구조 인식 중",
      progress: [],
      isCatchUpPending: false,
      cells: [],
      active_cell_index: null,
      prep_started_at: 0,
      prep_ended_at: null,
      prep_duration_ms: null,
    });
    render(<AnalyzePage />, { wrapper: wrap("/analyze/job-abc") });
    const btn = screen.getByTestId("stage-cancel-button");
    expect(btn).toBeDisabled();
    expect(btn.textContent).toContain("취소 중");
  });

  test("status='cancelled' → '분석이 취소되었습니다' 표시", () => {
    setState({ status: "cancelled" });
    render(<AnalyzePage />, { wrapper: wrap("/analyze/job-abc") });
    expect(screen.getByTestId("page-analyze-cancelled").textContent).toMatch(
      /분석이 취소되었습니다/,
    );
  });

  test("status='failed' → ErrorScreen + state.message 표시", () => {
    setState({
      status: "failed",
      code: "internal_error",
      stage: null,
      message: "내부 오류",
    });
    render(<AnalyzePage />, { wrapper: wrap("/analyze/job-abc") });
    expect(screen.getByTestId("page-analyze-failed").textContent).toMatch(
      /내부 오류/,
    );
  });

  test("status='gone' → GoneScreen + state.message 표시", () => {
    setState({ status: "gone", message: "분석 결과가 만료되었습니다." });
    render(<AnalyzePage />, { wrapper: wrap("/analyze/job-abc") });
    expect(screen.getByTestId("page-analyze-gone").textContent).toMatch(
      /분석 결과가 만료되었습니다/,
    );
  });

  test("status='opt_in_pending' → report-layout + OptInModal 옵션 표시", () => {
    setState({
      status: "opt_in_pending",
      jobId: "job-abc",
      reportInline: dummyReport() as Parameters<typeof setState>[0] extends { reportInline: infer R } ? R : never,
      fileName: "contract.pdf",
      completedAt: new Date("2026-05-13T00:00:00Z"),
    });
    render(<AnalyzePage />, { wrapper: wrap("/analyze/job-abc") });
    expect(screen.getByTestId("report-layout")).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: /저장하고 보기/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /진행/ })).toBeInTheDocument();
  });
});

describe("AnalyzePage ComparingDeluxe 통합", () => {
  beforeEach(() => {
    useAnalyzeMock.mockReset();
  });

  test("stage=comparing + cells 있음 → ComparingDeluxe 렌더", () => {
    setState({
      status: "streaming",
      jobId: "job-abc",
      stage: "comparing",
      stageLabel: "비교 분석 중",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      isCatchUpPending: false,
      cells: [
        {
          cell_id: "c0",
          cell_index: 0,
          title: "제1조",
          clause_ref: "§1",
          status: "running",
          agents: { a: { status: "pending", subtasks: [] }, b: { status: "pending", subtasks: [] }, judge: { status: "pending", subtasks: [] }, verifier: { status: "pending", subtasks: [] } },
        },
      ],
      active_cell_index: 0,
      prep_started_at: 0,
      prep_ended_at: null,
      prep_duration_ms: null,
    });
    render(<AnalyzePage />, { wrapper: wrap("/analyze/job-abc") });
    expect(screen.getByTestId("mock-deluxe")).toBeInTheDocument();
  });

  test("stage=parsing 일 때는 ComparingDeluxe 미렌더", () => {
    setState({
      status: "streaming",
      jobId: "job-abc",
      stage: "parsing",
      stageLabel: "표·조항 구조 인식 중",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      isCatchUpPending: false,
      cells: [],
      active_cell_index: null,
      prep_started_at: 0,
      prep_ended_at: null,
      prep_duration_ms: null,
    });
    render(<AnalyzePage />, { wrapper: wrap("/analyze/job-abc") });
    expect(screen.queryByTestId("mock-deluxe")).toBeNull();
  });

  test("status=tier1_fake 일 때 ComparingDeluxe 미렌더", () => {
    setState({
      status: "tier1_fake",
      jobId: "job-abc",
      reportId: "r1",
      reportInline: dummyReport() as Parameters<typeof setState>[0] extends { reportInline: infer R } ? R : never,
      stage: "parsing",
      stageLabel: "표·조항 구조 인식 중",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      fileName: "contract.pdf",
      completedAt: new Date("2026-05-13T00:00:00Z"),
    });
    render(<AnalyzePage />, { wrapper: wrap("/analyze/job-abc") });
    expect(screen.queryByTestId("mock-deluxe")).toBeNull();
  });
});
