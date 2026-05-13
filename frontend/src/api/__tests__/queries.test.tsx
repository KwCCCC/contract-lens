import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import {
  CONFIG_FALLBACK,
  type ReportResponse,
  type SampleMeta,
  useConfig,
  useReport,
  useSamples,
} from "../queries";

function makeWrapper(retry: boolean | number | ((c: number, e: unknown) => boolean) = false) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry, staleTime: Infinity } },
  });
  const Wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
  return { queryClient, Wrapper };
}

beforeEach(() => {
  vi.stubEnv("VITE_API_BASE", "http://test");
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe("queries", () => {
  test("useConfig 첫 렌더 즉시 CONFIG_FALLBACK placeholder 반환", () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(() =>
      new Promise(() => {
        // never resolves — placeholderData 가 첫 렌더 반환값
      }),
    );
    const { Wrapper } = makeWrapper();
    const { result } = renderHook(() => useConfig(), { wrapper: Wrapper });
    expect(result.current).toEqual(CONFIG_FALLBACK);
  });

  test("useConfig 503 → 최종 CONFIG_FALLBACK 유지 (retry 후 실패해도 placeholder)", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          type: "about:blank",
          title: "unavailable",
          status: 503,
          code: "service_unavailable",
        }),
        { status: 503, headers: { "content-type": "application/problem+json" } },
      ),
    );
    const { Wrapper } = makeWrapper(2);
    const { result } = renderHook(() => useConfig(), { wrapper: Wrapper });
    await waitFor(() => expect(fetchSpy).toHaveBeenCalled());
    // 최종 fallback 보장
    expect(result.current).toEqual(CONFIG_FALLBACK);
  });

  test("useSamples staleTime Infinity = setQueryData 후 fetch 호출 없음", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    const { Wrapper, queryClient } = makeWrapper();
    const samples: SampleMeta[] = [];
    queryClient.setQueryData(["samples"], samples);
    const { result } = renderHook(() => useSamples(), { wrapper: Wrapper });
    expect(result.current.data).toBe(samples);
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  test("useReport(id) cache hit = fetch 미호출 + data 반환", () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    const { Wrapper, queryClient } = makeWrapper();
    const report = {
      id: "r-1",
      clauses: [],
      created_at: "2026-05-13T00:00:00Z",
      risk_summary: {
        green_count: 0,
        yellow_count: 0,
        red_count: 0,
        score: 0,
        total_clauses: 0,
      },
    } as unknown as ReportResponse;
    queryClient.setQueryData(["report", "r-1"], report);
    const { result } = renderHook(() => useReport("r-1"), { wrapper: Wrapper });
    expect(result.current.data).toBe(report);
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  test("useReport(id) 404 → retry 미발동 (1회만 fetch)", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          type: "about:blank",
          title: "not found",
          status: 404,
          code: "not_found",
        }),
        { status: 404, headers: { "content-type": "application/problem+json" } },
      ),
    );
    // 기본 retry 정책을 함수 옵션 그대로 사용하기 위해 retry=true (queries.ts 내부의 retry callback 동작)
    const { Wrapper } = makeWrapper(true);
    renderHook(() => useReport("r-x"), { wrapper: Wrapper });
    await waitFor(() => expect(fetchSpy).toHaveBeenCalled());
    // 짧게 대기해도 추가 호출 없어야 함
    await new Promise((r) => setTimeout(r, 50));
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("useReport(id='') → enabled=false 로 fetch 미호출", () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    const { Wrapper } = makeWrapper();
    const { result } = renderHook(() => useReport(""), { wrapper: Wrapper });
    expect(result.current.fetchStatus).toBe("idle");
    expect(fetchSpy).not.toHaveBeenCalled();
  });
});
