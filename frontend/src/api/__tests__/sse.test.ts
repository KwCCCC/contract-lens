import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { ProblemError } from "@/api/problem";
import { openSseStream } from "@/api/sse";

interface MockEvent {
  data: string;
}

class MockEventSource {
  static last: MockEventSource | null = null;
  url: string;
  withCredentials: boolean;
  readyState: number = 0;
  onerror: ((ev: Event) => void) | null = null;
  static readonly CONNECTING = 0;
  static readonly OPEN = 1;
  static readonly CLOSED = 2;
  private listeners: Map<string, Array<(ev: MockEvent) => void>> = new Map();
  closeSpy = vi.fn();

  constructor(url: string, init?: { withCredentials?: boolean }) {
    this.url = url;
    this.withCredentials = init?.withCredentials ?? false;
    MockEventSource.last = this;
  }

  addEventListener(name: string, fn: (ev: MockEvent) => void): void {
    const arr = this.listeners.get(name) ?? [];
    arr.push(fn);
    this.listeners.set(name, arr);
  }

  emit(name: string, data: unknown): void {
    const payload = typeof data === "string" ? data : JSON.stringify(data);
    const arr = this.listeners.get(name) ?? [];
    for (const fn of arr) fn({ data: payload });
  }

  emitError(closed: boolean): void {
    if (closed) this.readyState = MockEventSource.CLOSED;
    this.onerror?.(new Event("error"));
  }

  close(): void {
    this.readyState = MockEventSource.CLOSED;
    this.closeSpy();
  }
}

beforeEach(() => {
  MockEventSource.last = null;
  vi.stubGlobal("EventSource", MockEventSource);
  vi.stubEnv("VITE_API_BASE", "http://test");
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

const stagePayload = (jobId = "job-1") => ({
  type: "stage" as const,
  seq: 1,
  job_id: jobId,
  stage: "parsing" as const,
  stage_label: "파싱 중",
  started_at: new Date().toISOString(),
  total_items: null,
});

describe("openSseStream", () => {
  test("constructs URL from VITE_API_BASE + jobId", () => {
    openSseStream("job-x", vi.fn(), vi.fn());
    expect(MockEventSource.last?.url).toBe("http://test/api/v1/jobs/job-x/events");
  });

  test("non-terminal event triggers onEvent only", () => {
    const onEvent = vi.fn();
    const onProblem = vi.fn();
    openSseStream("job-1", onEvent, onProblem);
    MockEventSource.last!.emit("stage", stagePayload());
    expect(onEvent).toHaveBeenCalledTimes(1);
    expect(onProblem).not.toHaveBeenCalled();
  });

  test("done sets terminal; subsequent onerror(closed) does NOT emit problem", () => {
    const onProblem = vi.fn();
    openSseStream("job-1", vi.fn(), onProblem);
    MockEventSource.last!.emit("done", {
      type: "done",
      seq: 5,
      job_id: "job-1",
      report_id: "rpt-1",
      stage_at_complete: "done",
    });
    MockEventSource.last!.emitError(true);
    expect(onProblem).not.toHaveBeenCalled();
  });

  test("cancelled sets terminal; subsequent onerror(closed) does NOT emit problem", () => {
    const onProblem = vi.fn();
    openSseStream("job-1", vi.fn(), onProblem);
    MockEventSource.last!.emit("cancelled", {
      type: "cancelled",
      seq: 3,
      job_id: "job-1",
      cancelled_at_stage: "parsing",
    });
    MockEventSource.last!.emitError(true);
    expect(onProblem).not.toHaveBeenCalled();
  });

  test("malformed JSON triggers onProblem(sse_malformed)", () => {
    const onProblem = vi.fn();
    openSseStream("job-1", vi.fn(), onProblem);
    MockEventSource.last!.emit("stage", "not-json-{");
    expect(onProblem).toHaveBeenCalledTimes(1);
    const err = onProblem.mock.calls[0]![0] as ProblemError;
    expect(err.detail.code).toBe("sse_malformed");
  });

  test("onerror with readyState=CLOSED and no terminal → onProblem(network_error)", () => {
    const onProblem = vi.fn();
    openSseStream("job-1", vi.fn(), onProblem);
    MockEventSource.last!.emitError(true);
    expect(onProblem).toHaveBeenCalledTimes(1);
    const err = onProblem.mock.calls[0]![0] as ProblemError;
    expect(err.detail.code).toBe("network_error");
  });

  test("onerror while readyState!==CLOSED is ignored (native auto-reconnect)", () => {
    const onProblem = vi.fn();
    openSseStream("job-1", vi.fn(), onProblem);
    MockEventSource.last!.emitError(false);
    expect(onProblem).not.toHaveBeenCalled();
  });

  test("cleanup closes EventSource and silences subsequent onerror", () => {
    const onProblem = vi.fn();
    const close = openSseStream("job-1", vi.fn(), onProblem);
    close();
    expect(MockEventSource.last!.closeSpy).toHaveBeenCalled();
    MockEventSource.last!.emitError(true);
    expect(onProblem).not.toHaveBeenCalled();
  });

  test("agent_started event triggers onEvent (listener registered)", () => {
    const onEvent = vi.fn();
    const onProblem = vi.fn();
    openSseStream("job-1", onEvent, onProblem);
    MockEventSource.last!.emit("agent_started", {
      type: "agent_started",
      seq: 10,
      cell_id: "c1",
      agent_id: "a",
      started_at: new Date().toISOString(),
    });
    expect(onEvent).toHaveBeenCalledTimes(1);
    expect(onProblem).not.toHaveBeenCalled();
  });

  test("all six agent event names have registered listeners", () => {
    const onEvent = vi.fn();
    openSseStream("job-1", onEvent, vi.fn());
    const agentEvents = [
      "agent_started",
      "agent_subtask_started",
      "agent_subtask_progress",
      "agent_subtask_done",
      "agent_message",
      "agent_done",
    ];
    for (const name of agentEvents) {
      MockEventSource.last!.emit(name, { type: name, seq: 1 });
    }
    expect(onEvent).toHaveBeenCalledTimes(agentEvents.length);
  });

  test("agent events are not terminal — onerror(closed) after still emits network_error", () => {
    const onProblem = vi.fn();
    openSseStream("job-1", vi.fn(), onProblem);
    MockEventSource.last!.emit("agent_done", {
      type: "agent_done",
      seq: 7,
      cell_id: "c1",
      agent_id: "a",
      duration_ms: 1200,
      status: "ok",
    });
    MockEventSource.last!.emitError(true);
    expect(onProblem).toHaveBeenCalledTimes(1);
    expect((onProblem.mock.calls[0]![0] as ProblemError).detail.code).toBe(
      "network_error",
    );
  });
});
