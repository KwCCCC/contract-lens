import type {
  CancelledEvent,
  DoneEvent,
  ErrorEvent as SseErrorEvent,
  ProgressEvent,
  SseSchema as SseEvent,
  StageEvent,
} from "@/api/events";

interface AgentStartedEvent {
  seq: number;
  type: "agent_started";
  cell_id: string;
  agent_id: string;
  started_at: string;
}
interface AgentSubtaskStartedEvent {
  seq: number;
  type: "agent_subtask_started";
  cell_id: string;
  agent_id: string;
  subtask_id: string;
  label: string;
  total?: number | null;
}
interface AgentSubtaskDoneEvent {
  seq: number;
  type: "agent_subtask_done";
  cell_id: string;
  agent_id: string;
  subtask_id: string;
  duration_ms: number;
}
interface AgentSubtaskProgressEvent {
  seq: number;
  type: "agent_subtask_progress";
  cell_id: string;
  agent_id: string;
  subtask_id: string;
  current: number;
  total: number;
}
interface AgentMessageEvent {
  seq: number;
  type: "agent_message";
  cell_id: string;
  agent_id: string;
  body: Record<string, unknown>;
  ts: string;
}
interface AgentDoneEvent {
  seq: number;
  type: "agent_done";
  cell_id: string;
  agent_id: string;
  duration_ms: number;
  status: "ok" | "failed";
}
interface AgentVerdictEvent {
  seq: number;
  type: "agent_verdict";
  cell_id: string;
  verdict: "pass" | "rewrite" | "fail";
  flags: string[];
}
interface AgentRewriteEvent {
  seq: number;
  type: "agent_rewrite";
  cell_id: string;
  attempt: number;
}

import type { AgentId } from "./agentState";
import type { AnalyzeEvent, ErrorCode, ProgressItem, ReportResponse } from "./state";

type TaggedSseEvent =
  | (StageEvent & { type: "stage" })
  | (ProgressEvent & { type: "progress" })
  | (DoneEvent & { type: "done" })
  | (SseErrorEvent & { type: "error" })
  | (CancelledEvent & { type: "cancelled" })
  | (AgentStartedEvent & { type: "agent_started" })
  | (AgentSubtaskStartedEvent & { type: "agent_subtask_started" })
  | (AgentSubtaskDoneEvent & { type: "agent_subtask_done" })
  | (AgentMessageEvent & { type: "agent_message" })
  | (AgentDoneEvent & { type: "agent_done" })
  | (AgentSubtaskProgressEvent & { type: "agent_subtask_progress" })
  | (AgentVerdictEvent & { type: "agent_verdict" })
  | (AgentRewriteEvent & { type: "agent_rewrite" });

function mapStage(event: StageEvent): AnalyzeEvent {
  return { type: "SSE_STAGE", stage: event.stage, stageLabel: event.stage_label, now: Date.now() };
}

function mapProgress(event: ProgressEvent): AnalyzeEvent | AnalyzeEvent[] {
  const itemId = event.item_id ?? null;
  const item: ProgressItem | null = itemId
    ? { id: itemId, label: event.item_label ?? "", status: event.item_status ?? "running" }
    : null;
  const progressAction: AnalyzeEvent = {
    type: "SSE_PROGRESS",
    item,
    itemsDone: event.items_done ?? null,
    itemsTotal: event.items_total ?? null,
  };
  if (event.stage === "comparing" && event.item_status === "running" && itemId) {
    const cellAction: AnalyzeEvent = {
      type: "CELL_STARTED",
      cell_id: itemId,
      cell_index: (event.items_done ?? 0),
      title: event.item_label ?? "",
      clause_ref: event.item_substep ?? "",
    };
    return [progressAction, cellAction];
  }
  if (event.stage === "comparing" && event.item_status === "done" && itemId) {
    const cellDone: AnalyzeEvent = { type: "CELL_DONE", cell_id: itemId };
    return [progressAction, cellDone];
  }
  return progressAction;
}

function mapDone(event: DoneEvent): AnalyzeEvent {
  if (event.report_id) return { type: "SSE_DONE_PERSISTED", reportId: event.report_id };
  return {
    type: "SSE_DONE_INLINE",
    report: event.report as unknown as ReportResponse,
    completedAt: new Date(),
  };
}

function mapError(event: SseErrorEvent): AnalyzeEvent {
  if (event.code === "gone") return { type: "GONE", message: event.message };
  return {
    type: "SSE_ERROR",
    code: event.code as ErrorCode,
    stage: event.stage ?? null,
    message: event.message,
  };
}

export function mapSseEventToAction(event: SseEvent): AnalyzeEvent | AnalyzeEvent[] | null {
  const tagged = event as TaggedSseEvent;
  switch (tagged.type) {
    case "stage": return mapStage(tagged);
    case "progress": return mapProgress(tagged);
    case "done": return mapDone(tagged);
    case "error": return mapError(tagged);
    case "cancelled": return { type: "SSE_CANCELLED" };
    case "agent_started":
      return {
        type: "AGENT_STARTED",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id as AgentId,
        started_at: new Date(tagged.started_at).getTime(),
      };
    case "agent_subtask_started":
      return {
        type: "AGENT_SUBTASK_STARTED",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id as AgentId,
        subtask_id: tagged.subtask_id,
        label: tagged.label,
      };
    case "agent_subtask_done":
      return {
        type: "AGENT_SUBTASK_DONE",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id as AgentId,
        subtask_id: tagged.subtask_id,
        duration_ms: tagged.duration_ms,
      };
    case "agent_message":
      return {
        type: "AGENT_MESSAGE",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id as AgentId,
        body: tagged.body as Record<string, unknown>,
        ts: new Date(tagged.ts).getTime(),
      };
    case "agent_done":
      return {
        type: "AGENT_DONE",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id as AgentId,
        duration_ms: tagged.duration_ms,
        status: tagged.status,
      };
    case "agent_subtask_progress":
      return {
        type: "AGENT_SUBTASK_PROGRESS",
        cell_id: tagged.cell_id,
        agent_id: tagged.agent_id as AgentId,
        subtask_id: tagged.subtask_id,
        current: tagged.current,
        total: tagged.total,
      };
    case "agent_verdict":
      return {
        type: "AGENT_VERDICT",
        cell_id: tagged.cell_id,
        verdict: tagged.verdict,
        flags: tagged.flags,
      };
    case "agent_rewrite":
      return {
        type: "AGENT_REWRITE",
        cell_id: tagged.cell_id,
        attempt: tagged.attempt,
      };
    default:
      return null;
  }
}
