import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ProblemError } from "@/api/problem";

import { InlineReportError } from "../InlineReportError";

describe("InlineReportError", () => {
  test("code='analysis_no_clauses' → amber tone + '분석 가능한 조항을 찾지 못했' 표시", () => {
    const err = new ProblemError({
      type: "about:blank",
      title: "분석 가능한 조항이 없음",
      status: 422,
      code: "analysis_no_clauses",
      detail: "다른 계약서로 다시 시도해주세요.",
    });
    render(<InlineReportError error={err} />);
    const box = screen.getByTestId("inline-report-error");
    expect(box).toHaveAttribute("data-tone", "amber");
    expect(box.textContent).toMatch(/분석 가능한 조항을 찾지 못했/);
    expect(box.textContent).toMatch(/다른 계약서로 다시 시도/);
  });

  test("status=404 → amber tone + '리포트를 찾을 수 없습니다' 표시", () => {
    const err = new ProblemError({
      type: "about:blank",
      title: "Not Found",
      status: 404,
      code: "not_found",
    });
    render(<InlineReportError error={err} />);
    const box = screen.getByTestId("inline-report-error");
    expect(box).toHaveAttribute("data-tone", "amber");
    expect(box.textContent).toMatch(/리포트를 찾을 수 없습니다/);
  });

  test("status=410 → amber tone + '리포트가 만료되었습니다' 표시", () => {
    const err = new ProblemError({
      type: "about:blank",
      title: "분석 결과가 만료되었습니다.",
      status: 410,
      code: "gone",
    });
    render(<InlineReportError error={err} />);
    const box = screen.getByTestId("inline-report-error");
    expect(box).toHaveAttribute("data-tone", "amber");
    expect(box.textContent).toMatch(/리포트가 만료되었습니다/);
    expect(box.textContent).toMatch(/분석 결과가 만료되었습니다/);
  });

  test("default (status=500) → red tone + errorMessage(e) 표시", () => {
    const err = new ProblemError({
      type: "about:blank",
      title: "Internal Server Error",
      status: 500,
      code: "internal_error",
    });
    render(<InlineReportError error={err} />);
    const box = screen.getByTestId("inline-report-error");
    expect(box).toHaveAttribute("data-tone", "red");
    expect(box.textContent).toMatch(/오류/);
    expect(box.textContent).toMatch(/Internal Server Error/);
  });

  test("default (title 비어있고 code 만) → FALLBACK 의 한국어 메시지 표시", () => {
    const err = new ProblemError({
      type: "about:blank",
      title: "",
      status: 500,
      code: "internal_error",
    });
    render(<InlineReportError error={err} />);
    expect(screen.getByTestId("inline-report-error").textContent).toMatch(
      /서버 오류가 발생했습니다/,
    );
  });
});
