import { act, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { useRecordedStream } from "../useRecordedStream";
import type { AnalyzeState, AnalyzeEvent } from "../state";
import type { SseRecording } from "@/api/queries";

const recording: SseRecording = {
  captured_at: "2026-05-16T00:00:00+00:00",
  duration_ms: 500,
  events: [
    { ts_ms: 0, type: "stage", payload: { stage: "queued", stage_label: "대기" } },
    { ts_ms: 200, type: "stage", payload: { stage: "parsing", stage_label: "파싱" } },
    { ts_ms: 500, type: "done", payload: { seq: 3, job_id: "j-1", report_id: "r-1", report: {} } },
  ],
};

const baseState: AnalyzeState = {
  status: "recorded_replay",
  sampleId: "sample-A",
  reportId: "r-1",
  fileName: "샘플",
  recording,
  stage: "queued",
  stageLabel: "대기",
  progress: [],
  itemsDone: null,
  itemsTotal: null,
  isCatchUpPending: false,
  cells: [],
  active_cell_index: null,
  prep_started_at: 0,
  prep_ended_at: null,
  prep_duration_ms: null,
};

describe("useRecordedStream", () => {
  it("events 를 ts_ms 순서대로 dispatch", () => {
    vi.useFakeTimers();
    const dispatched: AnalyzeEvent[] = [];
    const dispatch = (e: AnalyzeEvent) => { dispatched.push(e); };

    renderHook(() => useRecordedStream(baseState, dispatch));

    expect(dispatched.length).toBe(0);
    act(() => { vi.advanceTimersByTime(0); });
    expect(dispatched.length).toBeGreaterThanOrEqual(1);
    act(() => { vi.advanceTimersByTime(200); });
    expect(dispatched.length).toBeGreaterThanOrEqual(2);
    act(() => { vi.advanceTimersByTime(500); });
    expect(dispatched.length).toBeGreaterThanOrEqual(3);
    vi.useRealTimers();
  });

  it("unmount 시 남은 timeout cancel", () => {
    vi.useFakeTimers();
    const dispatched: AnalyzeEvent[] = [];
    const { unmount } = renderHook(() => useRecordedStream(baseState, (e) => dispatched.push(e)));
    unmount();
    act(() => { vi.advanceTimersByTime(2000); });
    expect(dispatched.length).toBe(0);
    vi.useRealTimers();
  });

  it("status 가 recorded_replay 가 아니면 무동작", () => {
    vi.useFakeTimers();
    const dispatched: AnalyzeEvent[] = [];
    renderHook(() => useRecordedStream({ status: "idle" }, (e) => dispatched.push(e)));
    act(() => { vi.advanceTimersByTime(1000); });
    expect(dispatched.length).toBe(0);
    vi.useRealTimers();
  });
});
