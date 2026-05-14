import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ReportScreenFigure } from "../ReportScreenFigure";

describe("ReportScreenFigure", () => {
  it("크래시 없이 렌더 + figure testid", () => {
    render(<ReportScreenFigure />);
    expect(screen.getByTestId("figure-report-screen")).toBeInTheDocument();
  });

  it("확정 리포트 구조 노출 — 제목 + 요약 라인 + 분석 정보 섹션", () => {
    render(<ReportScreenFigure />);
    expect(screen.getByText("상가 임대차계약서")).toBeInTheDocument();
    expect(screen.getByText("검토 권장 조항")).toBeInTheDocument();
    expect(screen.getByText("계약서 원본 (발췌)")).toBeInTheDocument();
    expect(screen.getByText("계약서 분석 정보")).toBeInTheDocument();
  });

  it("펼친 리스크 카드 — 내 계약 본문 + 표준·판례·통계 3행 비교", () => {
    render(<ReportScreenFigure />);
    expect(screen.getByText("내 계약 본문")).toBeInTheDocument();
    expect(screen.getByText("표준 대비")).toBeInTheDocument();
    expect(screen.getByText("판례 대비")).toBeInTheDocument();
    expect(screen.getByText("시장 통계 대비")).toBeInTheDocument();
  });
});
