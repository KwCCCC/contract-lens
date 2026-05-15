import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { AdminPage } from "../AdminPage";
import type { HealthSnapshot } from "../types";

const STORAGE_KEY = "admin_token";

function wrap(ui: ReactNode) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: 0 } },
  });
  return (
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

function mkSnapshot(): HealthSnapshot {
  return {
    uptime_sec: 1000,
    running_jobs: 2,
    total_cost_usd: 1.0,
    done_jobs: 10,
    cost_per_analysis_usd: 0.1,
    recent_errors: [],
    per_api_stats: [
      {
        api: "solar-pro-3",
        stage: "synth",
        calls: 5,
        avg_latency_ms: 1000,
        max_latency_ms: 2000,
        avg_tokens_in: 100,
        avg_tokens_out: 50,
        avg_cost_usd: 0.01,
        total_cost_usd: 0.5,
      },
    ],
  };
}

type FetchPayload = (url: string) => unknown;

function mockFetchByUrl(
  fetchSpy: ReturnType<typeof vi.fn>,
  payload: FetchPayload,
  ok = true,
  status = 200,
) {
  fetchSpy.mockImplementation((url: string) =>
    Promise.resolve({
      ok,
      status,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => payload(String(url)),
    }),
  );
}

function defaultPayload(url: string) {
  if (url.match(/\/admin\/cache\/entries$/)) {
    return { items: [], total: 0 };
  }
  return mkSnapshot();
}

describe("AdminPage", () => {
  let fetchSpy: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    sessionStorage.clear();
    fetchSpy = vi.fn();
    globalThis.fetch = fetchSpy as unknown as typeof globalThis.fetch;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("토큰 없으면 AdminAuthGate 표시", () => {
    render(wrap(<AdminPage />));
    expect(screen.getByTestId("admin-auth-gate")).toBeInTheDocument();
    expect(screen.queryByTestId("admin-dashboard")).toBeNull();
  });

  test("토큰 있으면 4 위젯 모두 mount (KPI / Donut / per-api / errors)", async () => {
    sessionStorage.setItem(STORAGE_KEY, "tk");
    mockFetchByUrl(fetchSpy, defaultPayload);
    render(wrap(<AdminPage />));
    await waitFor(() =>
      expect(screen.getByTestId("admin-dashboard")).toBeInTheDocument(),
    );
    expect(screen.getByTestId("kpi-running")).toBeInTheDocument();
    expect(screen.getByTestId("donut-chart")).toBeInTheDocument();
    expect(screen.getByTestId("per-api-table")).toBeInTheDocument();
    expect(screen.getByTestId("recent-errors-empty")).toBeInTheDocument();
  });

  test("401 응답 → token 제거 + AdminAuthGate 로 복귀", async () => {
    sessionStorage.setItem(STORAGE_KEY, "bad");
    fetchSpy.mockResolvedValue({
      ok: false,
      status: 401,
      headers: new Headers(),
      json: async () => ({}),
    });
    render(wrap(<AdminPage />));
    await waitFor(() =>
      expect(screen.getByTestId("admin-auth-gate")).toBeInTheDocument(),
    );
    expect(sessionStorage.getItem(STORAGE_KEY)).toBeNull();
  });

  test("토큰 입력 form 으로 새 토큰 저장 → dashboard 진입", async () => {
    sessionStorage.clear();
    mockFetchByUrl(fetchSpy, defaultPayload);
    render(wrap(<AdminPage />));
    fireEvent.change(screen.getByTestId("admin-token-input"), {
      target: { value: "new-tk" },
    });
    fireEvent.click(screen.getByTestId("admin-token-submit"));
    expect(sessionStorage.getItem(STORAGE_KEY)).toBe("new-tk");
    await waitFor(() =>
      expect(screen.getByTestId("admin-dashboard")).toBeInTheDocument(),
    );
  });
});
