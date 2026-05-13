import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { AdminKpiCards } from "../AdminKpiCards";
import type { HealthSnapshot } from "../types";

function snap(overrides: Partial<HealthSnapshot> = {}): HealthSnapshot {
  return {
    uptime_sec: 1000,
    running_jobs: 1,
    total_cost_usd: 0.42,
    done_jobs: 6,
    cost_per_analysis_usd: 0.07,
    recent_errors: [],
    per_api_stats: [],
    ...overrides,
  };
}

describe("AdminKpiCards", () => {
  test("3 카드 + 값 표시 ($0.42 / $0.07 / running 1)", () => {
    render(<AdminKpiCards snapshot={snap()} />);
    expect(screen.getByTestId("kpi-running").textContent).toMatch(/1/);
    expect(screen.getByTestId("kpi-total-cost").textContent).toMatch(/\$0\.42/);
    expect(screen.getByTestId("kpi-cost-per-analysis").textContent).toMatch(
      /\$0\.07/,
    );
  });

  test("running_jobs >= 3 → kpi-running highlight true", () => {
    render(<AdminKpiCards snapshot={snap({ running_jobs: 4 })} />);
    expect(screen.getByTestId("kpi-running")).toHaveAttribute("data-highlight", "true");
    expect(screen.getByTestId("kpi-running").className).toMatch(/highlight/);
  });

  test("running_jobs < 3 → kpi-running highlight false", () => {
    render(<AdminKpiCards snapshot={snap({ running_jobs: 2 })} />);
    expect(screen.getByTestId("kpi-running")).toHaveAttribute("data-highlight", "false");
  });

  test("recent_errors 5분 이내 → kpi-error-flag 표시", () => {
    const recentISO = new Date(Date.now() - 60 * 1000).toISOString();
    render(
      <AdminKpiCards
        snapshot={snap({
          recent_errors: [
            {
              created_at: recentISO,
              error_type: "UpstageRateLimitError",
              job_id: "j-1",
              mode: "B",
              stage: "parse",
            },
          ],
        })}
      />,
    );
    expect(screen.getByTestId("kpi-error-flag")).toBeInTheDocument();
  });

  test("recent_errors 가 5분 초과 → kpi-error-flag 미표시", () => {
    const oldISO = new Date(Date.now() - 10 * 60 * 1000).toISOString();
    render(
      <AdminKpiCards
        snapshot={snap({
          recent_errors: [
            {
              created_at: oldISO,
              error_type: "UpstageRateLimitError",
              job_id: "j-1",
              mode: "B",
              stage: "parse",
            },
          ],
        })}
      />,
    );
    expect(screen.queryByTestId("kpi-error-flag")).toBeNull();
  });
});
