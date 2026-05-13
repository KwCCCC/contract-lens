import type {
  CancelledEvent,
  DoneEvent,
  ErrorEvent as SseErrorEvent,
  ProgressEvent,
  SseSchema as SseEvent,
  StageEvent,
} from "@/api/events";

import type { AnalyzeEvent, ErrorCode, ProgressItem, ReportResponse } from "./state";

type TaggedSseEvent =
  | (StageEvent & { type: "stage" })
  | (ProgressEvent & { type: "progress" })
  | (DoneEvent & { type: "done" })
  | (SseErrorEvent & { type: "error" })
  | (CancelledEvent & { type: "cancelled" });

function mapStage(event: StageEvent): AnalyzeEvent {
  return {
    type: "SSE_STAGE",
    stage: event.stage,
    stageLabel: event.stage_label,
  };
}

function mapProgress(event: ProgressEvent): AnalyzeEvent {
  const itemId = event.item_id ?? null;
  const item: ProgressItem | null = itemId
    ? {
        id: itemId,
        label: event.item_label ?? "",
        status: event.item_status ?? "running",
      }
    : null;
  return {
    type: "SSE_PROGRESS",
    item,
    itemsDone: event.items_done ?? null,
    itemsTotal: event.items_total ?? null,
  };
}

function mapDone(event: DoneEvent): AnalyzeEvent {
  if (event.report_id) {
    return { type: "SSE_DONE_PERSISTED", reportId: event.report_id };
  }
  return {
    type: "SSE_DONE_INLINE",
    report: event.report as unknown as ReportResponse,
    completedAt: new Date(),
  };
}

function mapError(event: SseErrorEvent): AnalyzeEvent {
  if (event.code === "gone") {
    return { type: "GONE", message: event.message };
  }
  return {
    type: "SSE_ERROR",
    code: event.code as ErrorCode,
    stage: event.stage ?? null,
    message: event.message,
  };
}

export function mapSseEventToAction(event: SseEvent): AnalyzeEvent {
  const tagged = event as TaggedSseEvent;
  switch (tagged.type) {
    case "stage":
      return mapStage(tagged);
    case "progress":
      return mapProgress(tagged);
    case "done":
      return mapDone(tagged);
    case "error":
      return mapError(tagged);
    case "cancelled":
      return { type: "SSE_CANCELLED" };
  }
}
