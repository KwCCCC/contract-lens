import { renderHook } from "@testing-library/react";
import { act } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { AnalyzeEvent, AnalyzeState, JobStage } from "../state";
import {
  STAGE_PROPORTION,
  TICK_INTERVAL_MS,
  TIER1_TOTAL_SECONDS,
  useTierOneFakeStream,
} from "../useTierOneFakeStream";

interface MinimalClauseCard {
  id: string;
  clause_order: number;
  page: number;
}

function makeState(clauses: MinimalClauseCard[]): AnalyzeState {
  return {
    status: "tier1_fake",
    jobId: "job-1",
    reportId: "rpt-1",
    reportInline: {
      report_id: "rpt-1",
      job_id: "job-1",
      clauses: clauses as unknown[],
    },
    stage: "queued",
    stageLabel: "분석 요청 접수",
    progress: [],
    itemsDone: null,
    itemsTotal: null,
    fileName: "contract.pdf",
    completedAt: new Date(),
  };
}

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("useTierOneFakeStream", () => {
  test("STAGE_PROPORTION 합 = 1.0", () => {
    const sum = Object.values(STAGE_PROPORTION).reduce((a, b) => a + b, 0);
    expect(sum).toBeCloseTo(1.0, 5);
  });

  test("non tier1_fake status → no dispatch, no timer", () => {
    const dispatch = vi.fn<(e: AnalyzeEvent) => void>();
    const state: AnalyzeState = { status: "idle" };
    renderHook(() => useTierOneFakeStream(state, dispatch));
    act(() => {
      vi.advanceTimersByTime(20_000);
    });
    expect(dispatch).not.toHaveBeenCalled();
  });

  test("status 'tier1_fake' 진입 후 stage 변화 시 TIER1_FAKE_TICK dispatch", () => {
    const dispatch = vi.fn<(e: AnalyzeEvent) => void>();
    const state = makeState([
      { id: "c1", clause_order: 1, page: 1 },
      { id: "c2", clause_order: 2, page: 1 },
    ]);
    renderHook(() => useTierOneFakeStream(state, dispatch));
    act(() => {
      vi.advanceTimersByTime(1_000);
    });
    const stages = dispatch.mock.calls
      .map((c) => c[0])
      .filter((e): e is Extract<AnalyzeEvent, { type: "TIER1_FAKE_TICK" }> => e.type === "TIER1_FAKE_TICK")
      .map((e) => e.stage);
    expect(stages.length).toBeGreaterThan(0);
    expect(new Set(stages).has("queued") || new Set(stages).has("format_conversion") || new Set(stages).has("parsing")).toBe(true);
  });

  test("retrieving stage 진입 시 item dispatch (id label 합성)", () => {
    const dispatch = vi.fn<(e: AnalyzeEvent) => void>();
    const state = makeState([
      { id: "c-a", clause_order: 13, page: 1 },
      { id: "c-b", clause_order: 14, page: 2 },
    ]);
    renderHook(() => useTierOneFakeStream(state, dispatch));
    act(() => {
      vi.advanceTimersByTime(TIER1_TOTAL_SECONDS * 1000 - TICK_INTERVAL_MS);
    });
    const items = dispatch.mock.calls
      .map((c) => c[0])
      .filter((e): e is Extract<AnalyzeEvent, { type: "TIER1_FAKE_TICK" }> => e.type === "TIER1_FAKE_TICK" && Boolean(e.item))
      .map((e) => e.item!);
    expect(items.length).toBeGreaterThan(0);
    expect(items[0]!.label).toMatch(/제\d+조/);
    const labels = items.map((it) => it.label);
    expect(labels).toContain("제13조");
    expect(labels).toContain("제14조");
  });

  test("page asc 정렬: c2(page=1) → c1(page=2)", () => {
    const dispatch = vi.fn<(e: AnalyzeEvent) => void>();
    const state = makeState([
      { id: "c1", clause_order: 1, page: 2 },
      { id: "c2", clause_order: 2, page: 1 },
    ]);
    renderHook(() => useTierOneFakeStream(state, dispatch));
    act(() => {
      vi.advanceTimersByTime(TIER1_TOTAL_SECONDS * 1000 - TICK_INTERVAL_MS);
    });
    const items = dispatch.mock.calls
      .map((c) => c[0])
      .filter((e): e is Extract<AnalyzeEvent, { type: "TIER1_FAKE_TICK" }> => e.type === "TIER1_FAKE_TICK" && Boolean(e.item));
    const firstRunning = items.find((e) => e.item!.status === "running");
    expect(firstRunning?.item?.id).toBe("c2");
  });

  test("totalMs 도달 시 TIER1_FAKE_DONE dispatch", () => {
    const dispatch = vi.fn<(e: AnalyzeEvent) => void>();
    const state = makeState([{ id: "c1", clause_order: 1, page: 1 }]);
    renderHook(() => useTierOneFakeStream(state, dispatch));
    act(() => {
      vi.advanceTimersByTime(TIER1_TOTAL_SECONDS * 1000 + 200);
    });
    const done = dispatch.mock.calls
      .map((c) => c[0])
      .find((e) => e.type === "TIER1_FAKE_DONE");
    expect(done).toBeDefined();
  });

  test("unmount 시 setInterval cleanup", () => {
    const dispatch = vi.fn<(e: AnalyzeEvent) => void>();
    const state = makeState([{ id: "c1", clause_order: 1, page: 1 }]);
    const { unmount } = renderHook(() => useTierOneFakeStream(state, dispatch));
    act(() => {
      vi.advanceTimersByTime(500);
    });
    const before = dispatch.mock.calls.length;
    unmount();
    act(() => {
      vi.advanceTimersByTime(5_000);
    });
    expect(dispatch.mock.calls.length).toBe(before);
  });

  test("clauses 빈 배열 (위반 0) → item dispatch 없이 stage 진행", () => {
    const dispatch = vi.fn<(e: AnalyzeEvent) => void>();
    const state = makeState([]);
    renderHook(() => useTierOneFakeStream(state, dispatch));
    act(() => {
      vi.advanceTimersByTime(TIER1_TOTAL_SECONDS * 1000 + 200);
    });
    const itemCount = dispatch.mock.calls
      .map((c) => c[0])
      .filter((e): e is Extract<AnalyzeEvent, { type: "TIER1_FAKE_TICK" }> => e.type === "TIER1_FAKE_TICK" && Boolean(e.item))
      .length;
    expect(itemCount).toBe(0);
    const stageOnly = dispatch.mock.calls
      .map((c) => c[0])
      .some((e) => e.type === "TIER1_FAKE_TICK");
    expect(stageOnly).toBe(true);
    const done = dispatch.mock.calls.map((c) => c[0]).find((e) => e.type === "TIER1_FAKE_DONE");
    expect(done).toBeDefined();
  });
});

// JobStage type 사용 (lint noUnusedLocals 회피)
const _jobStageType: JobStage = "queued";
void _jobStageType;
