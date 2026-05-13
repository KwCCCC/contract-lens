import { describe, expect, test } from "vitest";

import type { SseSchema as SseEvent } from "@/api/events";

import { mapSseEventToAction } from "../sseMapper";

describe("mapSseEventToAction", () => {
  test("stage event → SSE_STAGE", () => {
    const event = {
      type: "stage",
      seq: 1,
      stage: "parsing",
      stage_label: "파싱 중",
      started_at: "2026-05-13T00:00:00Z",
    } as unknown as SseEvent;
    const action = mapSseEventToAction(event);
    expect(action).toEqual({
      type: "SSE_STAGE",
      stage: "parsing",
      stageLabel: "파싱 중",
    });
  });

  test("progress event with item_id → SSE_PROGRESS with item", () => {
    const event = {
      type: "progress",
      seq: 2,
      stage: "retrieving",
      item_id: "c-1",
      item_label: "제1조",
      item_status: "running",
      items_done: 1,
      items_total: 5,
    } as unknown as SseEvent;
    const action = mapSseEventToAction(event);
    expect(action).toEqual({
      type: "SSE_PROGRESS",
      item: { id: "c-1", label: "제1조", status: "running" },
      itemsDone: 1,
      itemsTotal: 5,
    });
  });

  test("progress event without item_id → SSE_PROGRESS with item=null", () => {
    const event = {
      type: "progress",
      seq: 3,
      stage: "retrieving",
      items_done: 2,
      items_total: 5,
    } as unknown as SseEvent;
    const action = mapSseEventToAction(event);
    expect(action).toEqual({
      type: "SSE_PROGRESS",
      item: null,
      itemsDone: 2,
      itemsTotal: 5,
    });
  });

  test("done event with report_id → SSE_DONE_PERSISTED", () => {
    const event = {
      type: "done",
      seq: 4,
      job_id: "j-1",
      report_id: "r-1",
      report: { id: "r-1", clauses: [] },
    } as unknown as SseEvent;
    const action = mapSseEventToAction(event);
    expect(action).toEqual({ type: "SSE_DONE_PERSISTED", reportId: "r-1" });
  });

  test("done event without report_id → SSE_DONE_INLINE", () => {
    const event = {
      type: "done",
      seq: 5,
      job_id: "j-1",
      report: { id: "r-2", clauses: [{ id: "c1" }] },
    } as unknown as SseEvent;
    const action = mapSseEventToAction(event);
    expect(action.type).toBe("SSE_DONE_INLINE");
    if (action.type === "SSE_DONE_INLINE") {
      expect(action.report).toEqual({ id: "r-2", clauses: [{ id: "c1" }] });
      expect(action.completedAt).toBeInstanceOf(Date);
    }
  });

  test("error event (non-gone) → SSE_ERROR", () => {
    const event = {
      type: "error",
      seq: 6,
      code: "upstage_timeout",
      stage: "parsing",
      message: "Upstage timeout",
    } as unknown as SseEvent;
    const action = mapSseEventToAction(event);
    expect(action).toEqual({
      type: "SSE_ERROR",
      code: "upstage_timeout",
      stage: "parsing",
      message: "Upstage timeout",
    });
  });

  test("error event with code='gone' → GONE", () => {
    const event = {
      type: "error",
      seq: 7,
      code: "gone",
      message: "report expired",
    } as unknown as SseEvent;
    const action = mapSseEventToAction(event);
    expect(action).toEqual({ type: "GONE", message: "report expired" });
  });

  test("cancelled event → SSE_CANCELLED", () => {
    const event = { type: "cancelled", seq: 8 } as unknown as SseEvent;
    const action = mapSseEventToAction(event);
    expect(action).toEqual({ type: "SSE_CANCELLED" });
  });
});
