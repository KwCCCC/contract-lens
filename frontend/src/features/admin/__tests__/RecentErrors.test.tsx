import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { RecentErrors } from "../RecentErrors";
import type { RecentError } from "../types";

function err(overrides: Partial<RecentError> = {}): RecentError {
  return {
    created_at: new Date().toISOString(),
    error_type: "upstream_unavailable",
    job_id: "j-1",
    mode: "B",
    stage: "parse",
    ...overrides,
  };
}

describe("RecentErrors", () => {
  test("error_type 만 노출 (raw message 미수신 = PII 차단)", () => {
    render(<RecentErrors errors={[err({ error_type: "upstream_unavailable" })]} />);
    expect(screen.getByText("upstream_unavailable")).toBeInTheDocument();
  });

  test("5분 이상 지난 에러는 표시 안 함 (클라 가드)", () => {
    const old = new Date(Date.now() - 6 * 60 * 1000).toISOString();
    render(
      <RecentErrors
        errors={[err({ created_at: old, error_type: "old_err" })]}
      />,
    );
    expect(screen.queryByText("old_err")).toBeNull();
    expect(screen.getByText(/최근 에러 없음/)).toBeInTheDocument();
  });

  test("빈 errors → '최근 에러 없음'", () => {
    render(<RecentErrors errors={[]} />);
    expect(screen.getByText(/최근 에러 없음/)).toBeInTheDocument();
  });

  test("count_by_type 집계 + DESC 정렬 + '× N' 표시", () => {
    render(
      <RecentErrors
        errors={[
          err({ error_type: "a" }),
          err({ error_type: "a" }),
          err({ error_type: "b" }),
        ]}
      />,
    );
    expect(screen.getByTestId("recent-error-a").textContent).toMatch(/× 2/);
    expect(screen.getByTestId("recent-error-b").textContent).toMatch(/× 1/);
  });
});
