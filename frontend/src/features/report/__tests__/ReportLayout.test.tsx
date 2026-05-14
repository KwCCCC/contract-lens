import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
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
    original_filename: "근로계약서.pdf",
    clauses: [clause({ id: "c1" })],
    risk_summary: {
      total_clauses: 12,
      red_count: 1,
      amber_count: 2,
      green_count: 9,
      score: 0.7,
      level: "medium",
    },
    ...overrides,
  } as ReportResponse;
}

function renderLayout(report = makeReport()) {
  return render(
    <MemoryRouter>
      <ReportLayout report={report} />
    </MemoryRouter>,
  );
}

describe("ReportLayout", () => {
  test("sticky aside + clause-viewer + risk-list mount", () => {
    renderLayout();
    expect(screen.getByTestId("clause-viewer-sticky").className).toMatch(/sticky/);
    expect(screen.getByTestId("clause-viewer")).toBeInTheDocument();
    expect(screen.getByTestId("risk-list")).toBeInTheDocument();
  });

  test("hero: 위법 의심 텍스트 + 날짜 + sub-line 차이 N개 메시지 (red>0)", () => {
    renderLayout(
      makeReport({
        risk_summary: {
          total_clauses: 35,
          red_count: 3,
          amber_count: 2,
          green_count: 5,
          score: 0.5,
          level: "high",
        },
      }),
    );
    const hero = screen.getByTestId("hero-summary");
    expect(hero.textContent).toMatch(/위법 의심/);
    expect(hero.textContent).toMatch(/2026/);
    expect(hero.textContent).toMatch(/5개 차이/);
  });

  test("hero sub-line: red=0 && amber>0 → '표준과 차이가 있는 N개 조항' 메시지", () => {
    renderLayout(
      makeReport({
        risk_summary: {
          total_clauses: 12,
          red_count: 0,
          amber_count: 4,
          green_count: 6,
          score: 0.7,
          level: "medium",
        },
      }),
    );
    expect(screen.getByTestId("hero-summary").textContent).toMatch(/4개 조항/);
  });

  test("hero sub-line: red=0 && amber=0 → '검출된 차이가 없습니다' 메시지", () => {
    renderLayout(
      makeReport({
        risk_summary: {
          total_clauses: 8,
          red_count: 0,
          amber_count: 0,
          green_count: 8,
          score: 1,
          level: "low",
        },
      }),
    );
    expect(screen.getByTestId("hero-summary").textContent).toMatch(
      /검출된 차이가 없/,
    );
  });

  test("RiskSummaryLine 의 '검토 권장' textContent 표시", () => {
    renderLayout();
    expect(screen.getByTestId("hero-summary").textContent).toMatch(
      /검토 권장/,
    );
  });

  test("original_filename null → '계약서 분석 결과' fallback", () => {
    render(<ReportLayout report={makeReport({ original_filename: null })} />);
    expect(screen.getByTestId("hero-summary").textContent).toMatch(
      /계약서 분석 결과/,
    );
  });

  test("clauses=[] 안전 (mount 완료, page-indicator '1 / 1' 표시)", () => {
    renderLayout(makeReport({ clauses: [] }));
    expect(screen.getByTestId("page-indicator").textContent).toMatch(/1 \/ 1/);
  });

  test("다른 페이지 조항 RiskCard hover → ClauseViewer 가 그 조항 페이지로 전환", () => {
    // jsdom 은 Element.scrollTo 미구현 — ClauseViewer 의 scroll 효과가 같이 돈다
    const originalScrollTo = HTMLElement.prototype.scrollTo;
    HTMLElement.prototype.scrollTo =
      vi.fn() as unknown as typeof HTMLElement.prototype.scrollTo;
    try {
      const report = makeReport({
        clauses: [
          clause({ id: "c1", page: 1, severity: "red", clause_order: 1 }),
          clause({ id: "c2", page: 2, severity: "red", clause_order: 2 }),
        ],
      });
      render(<ReportLayout report={report} />);
      // 초기 currentPage = 1 → page-2 조항 c2 는 ClauseViewer 에 미렌더
      expect(document.querySelector('[data-clause="c1"]')).toBeTruthy();
      expect(document.querySelector('[data-clause="c2"]')).toBeFalsy();
      // c2 카드 hover → activeClauseId=c2 → currentPage 가 2 로 동기화
      fireEvent.mouseEnter(screen.getByTestId("risk-card-c2"));
      expect(document.querySelector('[data-clause="c2"]')).toBeTruthy();
    } finally {
      HTMLElement.prototype.scrollTo = originalScrollTo;
    }
  });

  test("AdminCTAPanel renders when 체불 위험 있음", () => {
    const report = makeReport({
      clauses: [
        clause({
          id: "c-wage",
          dimension_keys: ["wage_weekly_rest"],
          severity: "red",
        }),
      ],
    });
    renderLayout(report);
    expect(screen.getByTestId("admin-cta-panel")).toBeInTheDocument();
  });

  test("AdminCTAPanel 미렌더 when 체불 dimension 없음", () => {
    renderLayout();
    expect(screen.queryByTestId("admin-cta-panel")).not.toBeInTheDocument();
  });

  test("renders locked ChatbotBubble in analysis page", () => {
    renderLayout();
    expect(screen.getByTestId("chatbot-bubble")).toBeInTheDocument();
  });
});

describe("ReportInlineWithOptIn", () => {
  test("ReportLayout + OptInModal 둘 다 mount + 저장 선택 후 진행 시 onAnswer(true)", () => {
    const state = {
      status: "opt_in_pending",
      jobId: "j-1",
      reportInline: makeReport() as unknown,
      fileName: "contract.pdf",
      completedAt: new Date("2026-05-13T00:00:00Z"),
    } as unknown as Extract<AnalyzeState, { status: "opt_in_pending" }>;
    const onAnswer = vi.fn();
    render(
      <MemoryRouter>
        <ReportInlineWithOptIn state={state} onAnswer={onAnswer} pending={false} />
      </MemoryRouter>,
    );
    expect(screen.getByTestId("report-layout")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("radio", { name: /저장하고 보기/ }));
    fireEvent.click(screen.getByRole("button", { name: /진행/ }));
    expect(onAnswer).toHaveBeenCalledWith(true);
  });

  test("ReportInlineWithOptIn: 이번만 보기 선택 후 진행 시 onAnswer(false)", () => {
    const state = {
      status: "opt_in_pending",
      jobId: "j-1",
      reportInline: makeReport() as unknown,
      fileName: "contract.pdf",
      completedAt: new Date("2026-05-13T00:00:00Z"),
    } as unknown as Extract<AnalyzeState, { status: "opt_in_pending" }>;
    const onAnswer = vi.fn();
    render(
      <MemoryRouter>
        <ReportInlineWithOptIn state={state} onAnswer={onAnswer} pending={false} />
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole("radio", { name: /이번만 보기/ }));
    fireEvent.click(screen.getByRole("button", { name: /진행/ }));
    expect(onAnswer).toHaveBeenCalledWith(false);
  });
});
