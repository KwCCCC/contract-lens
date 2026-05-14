import { describe, expect, test } from "vitest";

import type { SseSchema as SseEvent } from "@/api/events";

import { mapSseEventToAction } from "../sseMapper";
import type { AnalyzeEvent } from "../state";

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
    expect(action).toMatchObject({
      type: "SSE_STAGE",
      stage: "parsing",
      stageLabel: "파싱 중",
      now: expect.any(Number),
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
    if (Array.isArray(action) || action === null) throw new Error("expected single action");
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

describe("sseMapper — agent_* events", () => {
  test("agent_started 매핑", () => {
    const action = mapSseEventToAction({
      type: "agent_started",
      seq: 10,
      cell_id: "c1",
      agent_id: "a",
      started_at: "2026-05-14T00:00:00Z",
    } as unknown as SseEvent);
    expect(action).toEqual({
      type: "AGENT_STARTED",
      cell_id: "c1",
      agent_id: "a",
      started_at: expect.any(Number),
    });
  });

  test("agent_subtask_started 매핑", () => {
    const action = mapSseEventToAction({
      type: "agent_subtask_started",
      seq: 11,
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      label: "금지 단어",
      total: null,
    } as unknown as SseEvent);
    expect(action).toEqual({
      type: "AGENT_SUBTASK_STARTED",
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      label: "금지 단어",
    });
  });

  test("agent_subtask_done 매핑", () => {
    const action = mapSseEventToAction({
      type: "agent_subtask_done",
      seq: 12,
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      duration_ms: 400,
    } as unknown as SseEvent);
    expect(action).toEqual({
      type: "AGENT_SUBTASK_DONE",
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      duration_ms: 400,
    });
  });

  test("agent_message 매핑", () => {
    const action = mapSseEventToAction({
      type: "agent_message",
      seq: 13,
      cell_id: "c1",
      agent_id: "judge",
      body: { summary: "차이" },
      ts: "2026-05-14T00:00:01Z",
    } as unknown as SseEvent);
    expect(action).toMatchObject({
      type: "AGENT_MESSAGE",
      cell_id: "c1",
      agent_id: "judge",
      body: { summary: "차이" },
    });
  });

  test("agent_done 매핑", () => {
    const action = mapSseEventToAction({
      type: "agent_done",
      seq: 14,
      cell_id: "c1",
      agent_id: "a",
      duration_ms: 5000,
      status: "ok",
    } as unknown as SseEvent);
    expect(action).toEqual({
      type: "AGENT_DONE",
      cell_id: "c1",
      agent_id: "a",
      duration_ms: 5000,
      status: "ok",
    });
  });

  test("agent_subtask_progress 매핑 = AGENT_SUBTASK_PROGRESS", () => {
    const action = mapSseEventToAction({
      type: "agent_subtask_progress",
      seq: 15,
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      current: 3,
      total: 5,
    } as unknown as SseEvent);
    expect(action).toEqual({
      type: "AGENT_SUBTASK_PROGRESS",
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      current: 3,
      total: 5,
    });
  });

  test("item_started 매핑 = CELL_STARTED (item_label 가 title)", () => {
    const action = mapSseEventToAction({
      type: "progress",
      seq: 5,
      stage: "comparing",
      item_id: "cell-0",
      item_label: "주 52시간 — §6",
      item_status: "running",
      item_substep: null,
      items_done: 0,
      items_total: 5,
    } as unknown as SseEvent);
    expect(Array.isArray(action)).toBe(true);
    const list = action as AnalyzeEvent[];
    expect(list.find((a) => a.type === "CELL_STARTED")).toMatchObject({
      cell_id: "cell-0",
      cell_index: 0,
      title: "주 52시간 — §6",
    });
    expect(list.find((a) => a.type === "SSE_PROGRESS")).toBeTruthy();
  });

  test("agent_verdict event → AGENT_VERDICT", () => {
    const event = {
      type: "agent_verdict",
      seq: 10,
      cell_id: "c-1",
      verdict: "rewrite",
      flags: ["단정 표현"],
    } as unknown as SseEvent;
    expect(mapSseEventToAction(event)).toEqual({
      type: "AGENT_VERDICT",
      cell_id: "c-1",
      verdict: "rewrite",
      flags: ["단정 표현"],
    });
  });

  test("agent_rewrite event → AGENT_REWRITE", () => {
    const event = {
      type: "agent_rewrite",
      seq: 11,
      cell_id: "c-1",
      attempt: 1,
    } as unknown as SseEvent;
    expect(mapSseEventToAction(event)).toEqual({
      type: "AGENT_REWRITE",
      cell_id: "c-1",
      attempt: 1,
    });
  });

  test("stage 이벤트 mapping 에 now 필드 추가", () => {
    const action = mapSseEventToAction({
      type: "stage",
      seq: 1,
      stage: "comparing",
      stage_label: "comparing",
      total_items: null,
      started_at: "2026-05-14T00:00:00Z",
    } as unknown as SseEvent);
    expect(action).toMatchObject({
      type: "SSE_STAGE",
      stage: "comparing",
      now: expect.any(Number),
    });
  });
});
