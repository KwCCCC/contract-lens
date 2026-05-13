import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { PerApiStatsTable } from "../PerApiStatsTable";
import type { PerApiStat } from "../types";

function stat(overrides: Partial<PerApiStat> = {}): PerApiStat {
  return {
    api: "solar-pro-3",
    stage: "synth",
    calls: 5,
    avg_latency_ms: 1000,
    max_latency_ms: 2000,
    avg_tokens_in: 100,
    avg_tokens_out: 50,
    avg_cost_usd: 0.01,
    total_cost_usd: 0.05,
    ...overrides,
  };
}

describe("PerApiStatsTable", () => {
  test("per_api_stats row 매핑 (api / calls / total_cost)", () => {
    const stats = [
      stat({ api: "parse", calls: 12, total_cost_usd: 0.2 }),
      stat({ api: "chat", calls: 25, total_cost_usd: 0.5 }),
    ];
    render(<PerApiStatsTable stats={stats} />);
    expect(screen.getByText("parse")).toBeInTheDocument();
    expect(screen.getByText("12")).toBeInTheDocument();
    expect(screen.getByText("$0.20")).toBeInTheDocument();
  });

  test("bar width 비율 = avg_latency_ms / max(avg_latency_ms)", () => {
    const stats = [
      stat({ api: "a", avg_latency_ms: 500 }),
      stat({ api: "b", avg_latency_ms: 1000 }),
    ];
    const { container } = render(<PerApiStatsTable stats={stats} />);
    const bars = container.querySelectorAll("[data-latency-bar]");
    expect((bars[0] as HTMLElement).style.width).toBe("50%");
    expect((bars[1] as HTMLElement).style.width).toBe("100%");
  });

  test("빈 stats → '통계 없음'", () => {
    render(<PerApiStatsTable stats={[]} />);
    expect(screen.getByText(/통계 없음/)).toBeInTheDocument();
  });

  test("calls=0 → row dim 처리 (data-dim='true' + 'dim' class)", () => {
    const stats = [stat({ api: "embed", calls: 0, total_cost_usd: 0 })];
    render(<PerApiStatsTable stats={stats} />);
    const row = screen.getByTestId("row-embed");
    expect(row).toHaveAttribute("data-dim", "true");
    expect(row.className).toMatch(/dim/);
  });
});
