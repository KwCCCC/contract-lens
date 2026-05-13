import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { act } from "react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { ProblemError } from "@/api/problem";

import type { ReportResponse } from "../state";
import { useAnalyze, type TierOneNavState } from "../useAnalyze";

type MockEventSourceInstance = {
  url: string;
  readyState: number;
  withCredentials: boolean;
  onerror: ((e?: unknown) => void) | null;
  listeners: Map<string, Array<(e: { data: string }) => void>>;
  addEventListener: (name: string, fn: (e: { data: string }) => void) => void;
  close: () => void;
  dispatchEvent: (name: string, data: unknown) => void;
};

const mockEventSources: MockEventSourceInstance[] = [];

class MockEventSource {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSED = 2;
  CONNECTING = 0;
  OPEN = 1;
  CLOSED = 2;
  url: string;
  readyState = 0;
  withCredentials = false;
  onerror: ((e?: unknown) => void) | null = null;
  listeners = new Map<string, Array<(e: { data: string }) => void>>();
  constructor(url: string, opts?: EventSourceInit) {
    this.url = url;
    this.withCredentials = opts?.withCredentials ?? false;
    const self = this as unknown as MockEventSourceInstance;
    self.dispatchEvent = (name: string, data: unknown) => {
      const fns = this.listeners.get(name) ?? [];
      for (const fn of fns) fn({ data: JSON.stringify(data) });
    };
    mockEventSources.push(self);
  }
  addEventListener(name: string, fn: (e: { data: string }) => void) {
    const arr = this.listeners.get(name) ?? [];
    arr.push(fn);
    this.listeners.set(name, arr);
  }
  close() {
    this.readyState = 2;
  }
}

vi.stubGlobal("EventSource", MockEventSource as unknown as typeof EventSource);

function wrapper(initial?: { pathname?: string; state?: TierOneNavState | null }) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  const entries = initial?.state
    ? [{ pathname: initial.pathname ?? "/analyze/job-1", state: initial.state }]
    : [initial?.pathname ?? "/analyze/job-1"];
  const Wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={entries}>{children}</MemoryRouter>
    </QueryClientProvider>
  );
  return { queryClient, Wrapper };
}

beforeEach(() => {
  vi.stubEnv("VITE_API_BASE", "http://test");
  mockEventSources.length = 0;
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe("useAnalyze", () => {
  test("router state tier1 + cached report → initial state tier1_fake", () => {
    const { queryClient, Wrapper } = wrapper({
      state: { tier1: true, reportId: "r-1", fileName: "contract.pdf" },
    });
    const report: ReportResponse = {
      report_id: "r-1",
      job_id: "job-1",
      clauses: [],
    };
    queryClient.setQueryData(["report", "r-1"], report);
    const { result } = renderHook(() => useAnalyze("job-1"), { wrapper: Wrapper });
    expect(result.current.state.status).toBe("tier1_fake");
    if (result.current.state.status === "tier1_fake") {
      expect(result.current.state.reportId).toBe("r-1");
      expect(result.current.state.fileName).toBe("contract.pdf");
      expect(result.current.state.reportInline).toBe(report);
    }
  });

  test("no router state + jobId → initial state streaming + isCatchUpPending=true", () => {
    const { Wrapper } = wrapper();
    const { result } = renderHook(() => useAnalyze("job-1"), { wrapper: Wrapper });
    expect(result.current.state.status).toBe("streaming");
    if (result.current.state.status === "streaming") {
      expect(result.current.state.jobId).toBe("job-1");
      expect(result.current.state.isCatchUpPending).toBe(true);
    }
  });

  test("streaming 진입 시 EventSource open + stage event dispatch", async () => {
    const { Wrapper } = wrapper();
    const { result } = renderHook(() => useAnalyze("job-9"), { wrapper: Wrapper });
    await waitFor(() => expect(mockEventSources.length).toBe(1));
    const es = mockEventSources[0]!;
    expect(es.url).toBe("http://test/api/v1/jobs/job-9/events");
    act(() => {
      es.dispatchEvent("stage", {
        type: "stage",
        seq: 1,
        stage: "parsing",
        stage_label: "파싱 중",
        started_at: "2026-05-13T00:00:00Z",
      });
    });
    expect(result.current.state.status).toBe("streaming");
    if (result.current.state.status === "streaming") {
      expect(result.current.state.stage).toBe("parsing");
      expect(result.current.state.stageLabel).toBe("파싱 중");
      expect(result.current.state.isCatchUpPending).toBe(false);
    }
  });

  test("cancel() → CANCEL_CLICKED dispatch + POST /cancel 호출", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(null, { status: 204 }),
    );
    const { Wrapper } = wrapper();
    const { result } = renderHook(() => useAnalyze("job-cancel"), {
      wrapper: Wrapper,
    });
    expect(result.current.state.status).toBe("streaming");
    await act(async () => {
      await result.current.cancel();
    });
    expect(result.current.state.status).toBe("cancel_requested");
    const cancelCall = fetchSpy.mock.calls.find(([arg]) => {
      const url = arg instanceof Request ? arg.url : String(arg);
      return url.includes("/api/v1/jobs/job-cancel/cancel");
    });
    expect(cancelCall).toBeDefined();
    const req = cancelCall![0] as Request;
    expect(req.method).toBe("POST");
  });

  test("optIn(true) → isOptInSubmitting 토글 + OPT_IN_SUBMITTED", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ report_id: "r-99" }), {
        status: 200,
        headers: { "content-type": "application/json" },
      }),
    );
    const { Wrapper } = wrapper();
    const inline: ReportResponse = { report_id: "", job_id: "job-x" };
    const { result } = renderHook(() => useAnalyze("job-x"), { wrapper: Wrapper });
    act(() => {
      result.current.dispatch({
        type: "SSE_DONE_INLINE",
        report: inline,
        completedAt: new Date(),
      });
    });
    expect(result.current.state.status).toBe("opt_in_pending");
    await act(async () => {
      await result.current.optIn(true);
    });
    expect(result.current.isOptInSubmitting).toBe(false);
    expect(result.current.state.status).toBe("opt_in_redirect");
    if (result.current.state.status === "opt_in_redirect") {
      expect(result.current.state.reportId).toBe("r-99");
    }
    expect(fetchSpy).toHaveBeenCalled();
  });

  test("optIn 410 → GONE state", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          type: "about:blank",
          title: "report expired",
          status: 410,
          code: "gone",
        }),
        { status: 410, headers: { "content-type": "application/problem+json" } },
      ),
    );
    const { Wrapper } = wrapper();
    const { result } = renderHook(() => useAnalyze("job-g"), { wrapper: Wrapper });
    act(() => {
      result.current.dispatch({
        type: "SSE_DONE_INLINE",
        report: { report_id: "", job_id: "job-g" },
        completedAt: new Date(),
      });
    });
    await act(async () => {
      await result.current.optIn(true);
    });
    expect(result.current.state.status).toBe("gone");
  });

  test("unmount 후 SSE event 도착 시 dispatch skip (isMountedRef guard)", async () => {
    const { Wrapper } = wrapper();
    const { result, unmount } = renderHook(() => useAnalyze("job-um"), {
      wrapper: Wrapper,
    });
    await waitFor(() => expect(mockEventSources.length).toBe(1));
    const es = mockEventSources[0]!;
    const statusBefore = result.current.state.status;
    unmount();
    expect(() =>
      es.dispatchEvent("stage", {
        type: "stage",
        seq: 1,
        stage: "parsing",
        stage_label: "x",
        started_at: "2026-05-13T00:00:00Z",
      }),
    ).not.toThrow();
    expect(result.current.state.status).toBe(statusBefore);
  });

  test("optIn(false) → OPT_IN_DECLINED", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({}), {
        status: 200,
        headers: { "content-type": "application/json" },
      }),
    );
    const { Wrapper } = wrapper();
    const { result } = renderHook(() => useAnalyze("job-d"), { wrapper: Wrapper });
    act(() => {
      result.current.dispatch({
        type: "SSE_DONE_INLINE",
        report: { report_id: "", job_id: "job-d" },
        completedAt: new Date(),
      });
    });
    await act(async () => {
      await result.current.optIn(false);
    });
    expect(result.current.state.status).toBe("opt_in_declined");
  });
});

// type-only usage to satisfy noUnusedImports
void ProblemError;
