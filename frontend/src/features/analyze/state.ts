import {
  applyAgentDone,
  applyAgentMessage,
  applyAgentRewrite,
  applyAgentStarted,
  applyAgentSubtaskDone,
  applyAgentSubtaskProgress,
  applyAgentSubtaskStarted,
  applyAgentVerdict,
  applyCellDone,
  applyCellStarted,
  type AgentId,
  type CellSlice,
} from "./agentState";
import type { SseRecording } from "@/api/queries";

export type JobStage =
  | "queued"
  | "format_conversion"
  | "validate_post_conversion"
  | "parsing"
  | "extracting"
  | "classifying"
  | "retrieving"
  | "comparing"
  | "assembling"
  | "done";

export type ErrorCode =
  | "no_clauses"
  | "schema_mismatch"
  | "quota_exceeded"
  | "upstage_network_error"
  | "upstage_timeout"
  | "upstage_bad_request"
  | "upstage_auth_error"
  | "upstage_credit_exhausted"
  | "internal_error"
  | "gone";

export type ReportResponse = {
  report_id: string;
  job_id: string | null;
  clauses?: unknown[];
  [k: string]: unknown;
};

export type ProgressItem = {
  id: string;
  label: string;
  status: "queued" | "running" | "done" | "failed";
};

export type AnalyzeState =
  | { status: "idle" }
  | { status: "uploading"; controller: AbortController }
  | {
      status: "tier1_fake";
      jobId: string;
      reportId: string;
      reportInline: ReportResponse;
      stage: JobStage;
      stageLabel: string;
      progress: ProgressItem[];
      itemsDone: number | null;
      itemsTotal: number | null;
      fileName: string;
      completedAt: Date;
    }
  | { status: "tier1_redirect"; reportId: string }
  | {
      status: "streaming";
      jobId: string;
      stage: JobStage;
      stageLabel: string;
      progress: ProgressItem[];
      itemsDone: number | null;
      itemsTotal: number | null;
      isCatchUpPending: boolean;
      cells: CellSlice[];
      active_cell_index: number | null;
      prep_started_at: number;
      prep_ended_at: number | null;
      prep_duration_ms: number | null;
    }
  | {
      status: "cancel_requested";
      jobId: string;
      stage: JobStage;
      stageLabel: string;
      progress: ProgressItem[];
      isCatchUpPending: boolean;
      cells: CellSlice[];
      active_cell_index: number | null;
      prep_started_at: number;
      prep_ended_at: number | null;
      prep_duration_ms: number | null;
    }
  | {
      status: "recorded_replay";
      sampleId: string;
      reportId: string;
      fileName: string;
      recording: SseRecording;
      stage: JobStage;
      stageLabel: string;
      progress: ProgressItem[];
      itemsDone: number | null;
      itemsTotal: number | null;
      isCatchUpPending: false;
      cells: CellSlice[];
      active_cell_index: number | null;
      prep_started_at: number;
      prep_ended_at: number | null;
      prep_duration_ms: number | null;
    }
  | {
      status: "opt_in_pending";
      jobId: string;
      reportInline: ReportResponse;
      fileName: string;
      completedAt: Date;
    }
  | { status: "opt_in_redirect"; reportId: string }
  | { status: "opt_in_declined"; reportInline: ReportResponse; fileName: string }
  | { status: "cancelled" }
  | { status: "failed"; code: ErrorCode; stage: JobStage | null; message: string }
  | { status: "gone"; message: string };

export type AnalyzeEvent =
  | { type: "SUBMIT"; file: File; consent: true }
  | { type: "TIER1_HIT"; reportId: string; report: ReportResponse; fileName: string }
  | { type: "TIER2_ACCEPTED"; jobId: string; fileName: string }
  | { type: "UPLOAD_FAILED"; code: ErrorCode; message: string }
  | {
      type: "TIER1_FAKE_TICK";
      stage: JobStage;
      stageLabel: string;
      item?: ProgressItem;
      itemsDone?: number;
      itemsTotal?: number;
    }
  | { type: "TIER1_FAKE_DONE" }
  | { type: "SSE_STAGE"; stage: JobStage; stageLabel: string; now: number }
  | { type: "CELL_STARTED"; cell_id: string; cell_index: number; title: string; clause_ref: string }
  | { type: "CELL_DONE"; cell_id: string }
  | { type: "AGENT_STARTED"; cell_id: string; agent_id: AgentId; started_at: number }
  | { type: "AGENT_SUBTASK_STARTED"; cell_id: string; agent_id: AgentId; subtask_id: string; label: string }
  | { type: "AGENT_SUBTASK_PROGRESS"; cell_id: string; agent_id: AgentId; subtask_id: string; current: number; total: number }
  | { type: "AGENT_SUBTASK_DONE"; cell_id: string; agent_id: AgentId; subtask_id: string; duration_ms: number }
  | { type: "AGENT_MESSAGE"; cell_id: string; agent_id: AgentId; body: Record<string, unknown>; ts: number }
  | { type: "AGENT_DONE"; cell_id: string; agent_id: AgentId; duration_ms: number; status: "ok" | "failed" }
  | { type: "AGENT_VERDICT"; cell_id: string; verdict: "pass" | "rewrite" | "fail"; flags: string[] }
  | { type: "AGENT_REWRITE"; cell_id: string; attempt: number }
  | {
      type: "SSE_PROGRESS";
      item: ProgressItem | null;
      itemsDone: number | null;
      itemsTotal: number | null;
    }
  | { type: "SSE_DONE_PERSISTED"; reportId: string }
  | { type: "SSE_DONE_INLINE"; report: ReportResponse; completedAt: Date }
  | { type: "SSE_ERROR"; code: ErrorCode; stage: JobStage | null; message: string }
  | { type: "SSE_CANCELLED" }
  | { type: "CANCEL_CLICKED" }
  | { type: "OPT_IN_SUBMITTED"; reportId: string }
  | { type: "OPT_IN_DECLINED" }
  | { type: "GONE"; message: string };

export type AnalyzeStatus = AnalyzeState["status"];
export type AnalyzeEventType = AnalyzeEvent["type"];

function mergeProgress(
  items: ProgressItem[],
  incoming: ProgressItem,
): ProgressItem[] {
  const idx = items.findIndex((x) => x.id === incoming.id);
  if (idx === -1) return [...items, incoming];
  return items.map((x, i) => (i === idx ? incoming : x));
}

type StreamingLike = Extract<
  AnalyzeState,
  { status: "streaming" | "recorded_replay" }
>;

function applyStreamingEvent<S extends StreamingLike>(
  state: S,
  event: AnalyzeEvent,
): S {
  if (event.type === "SSE_STAGE") {
    const PREP: JobStage[] = ["queued", "format_conversion", "validate_post_conversion"];
    const wasPrep = PREP.includes(state.stage);
    const isPrep = PREP.includes(event.stage);
    const prepJustEnded = wasPrep && !isPrep && state.prep_ended_at === null;
    return {
      ...state,
      stage: event.stage,
      stageLabel: event.stageLabel,
      isCatchUpPending: false,
      prep_ended_at: prepJustEnded ? event.now : state.prep_ended_at,
      prep_duration_ms: prepJustEnded ? event.now - state.prep_started_at : state.prep_duration_ms,
    };
  }
  if (event.type === "SSE_PROGRESS") {
    if (event.item) {
      return {
        ...state,
        progress: mergeProgress(state.progress, event.item),
        itemsDone: event.itemsDone,
        itemsTotal: event.itemsTotal,
        isCatchUpPending: false,
      };
    }
    return {
      ...state,
      itemsDone: event.itemsDone,
      itemsTotal: event.itemsTotal,
      isCatchUpPending: false,
    };
  }
  if (event.type === "CELL_STARTED") {
    const nextCells = applyCellStarted(state.cells, event);
    const idx = nextCells.findIndex((c) => c.cell_id === event.cell_id);
    return { ...state, cells: nextCells, active_cell_index: idx };
  }
  if (event.type === "CELL_DONE") {
    return { ...state, cells: applyCellDone(state.cells, event) };
  }
  if (event.type === "AGENT_STARTED") {
    const nextCells = applyAgentStarted(state.cells, event);
    const idx = nextCells.findIndex((c) => c.cell_id === event.cell_id);
    return {
      ...state,
      cells: nextCells,
      active_cell_index: idx >= 0 ? idx : state.active_cell_index,
    };
  }
  if (event.type === "AGENT_SUBTASK_STARTED") {
    return { ...state, cells: applyAgentSubtaskStarted(state.cells, event) };
  }
  if (event.type === "AGENT_SUBTASK_PROGRESS") {
    return { ...state, cells: applyAgentSubtaskProgress(state.cells, event) };
  }
  if (event.type === "AGENT_SUBTASK_DONE") {
    return { ...state, cells: applyAgentSubtaskDone(state.cells, event) };
  }
  if (event.type === "AGENT_MESSAGE") {
    return { ...state, cells: applyAgentMessage(state.cells, event) };
  }
  if (event.type === "AGENT_DONE") {
    return { ...state, cells: applyAgentDone(state.cells, event) };
  }
  if (event.type === "AGENT_VERDICT") {
    return { ...state, cells: applyAgentVerdict(state.cells, event) };
  }
  if (event.type === "AGENT_REWRITE") {
    return { ...state, cells: applyAgentRewrite(state.cells, event) };
  }
  return state;
}

export const initialState: AnalyzeState = { status: "idle" };

export function analyzeReducer(
  state: AnalyzeState,
  event: AnalyzeEvent,
): AnalyzeState {
  switch (state.status) {
    case "idle":
      if (event.type === "SUBMIT") {
        return { status: "uploading", controller: new AbortController() };
      }
      return state;

    case "uploading":
      if (event.type === "TIER1_HIT") {
        return {
          status: "tier1_fake",
          jobId: "",
          reportId: event.reportId,
          reportInline: event.report,
          stage: "queued",
          stageLabel: "분석 요청 접수",
          progress: [],
          itemsDone: null,
          itemsTotal: null,
          fileName: event.fileName,
          completedAt: new Date(),
        };
      }
      if (event.type === "TIER2_ACCEPTED") {
        return {
          status: "streaming",
          jobId: event.jobId,
          stage: "queued",
          stageLabel: "재연결 중",
          progress: [],
          itemsDone: null,
          itemsTotal: null,
          isCatchUpPending: true,
          cells: [],
          active_cell_index: null,
          prep_started_at: Date.now(),
          prep_ended_at: null,
          prep_duration_ms: null,
        };
      }
      if (event.type === "UPLOAD_FAILED") {
        return {
          status: "failed",
          code: event.code,
          stage: null,
          message: event.message,
        };
      }
      return state;

    case "tier1_fake":
      if (event.type === "TIER1_FAKE_TICK") {
        return {
          ...state,
          stage: event.stage,
          stageLabel: event.stageLabel,
          progress: event.item
            ? mergeProgress(state.progress, event.item)
            : state.progress,
          itemsDone: event.itemsDone ?? state.itemsDone,
          itemsTotal: event.itemsTotal ?? state.itemsTotal,
        };
      }
      if (event.type === "TIER1_FAKE_DONE") {
        return { status: "tier1_redirect", reportId: state.reportId };
      }
      return state;

    case "streaming":
      if (event.type === "SSE_DONE_PERSISTED") {
        return { status: "opt_in_redirect", reportId: event.reportId };
      }
      if (event.type === "SSE_DONE_INLINE") {
        const fileName =
          (typeof sessionStorage !== "undefined" &&
            sessionStorage.getItem(`job_${state.jobId}_filename`)) ||
          "업로드한 파일";
        return {
          status: "opt_in_pending",
          jobId: state.jobId,
          reportInline: event.report,
          fileName,
          completedAt: event.completedAt,
        };
      }
      if (event.type === "SSE_ERROR") {
        return {
          status: "failed",
          code: event.code,
          stage: event.stage,
          message: event.message,
        };
      }
      if (event.type === "SSE_CANCELLED") {
        return { status: "cancelled" };
      }
      if (event.type === "CANCEL_CLICKED") {
        return {
          status: "cancel_requested",
          jobId: state.jobId,
          stage: state.stage,
          stageLabel: state.stageLabel,
          progress: state.progress,
          isCatchUpPending: state.isCatchUpPending,
          cells: state.cells,
          active_cell_index: state.active_cell_index,
          prep_started_at: state.prep_started_at,
          prep_ended_at: state.prep_ended_at,
          prep_duration_ms: state.prep_duration_ms,
        };
      }
      if (event.type === "GONE") {
        return { status: "gone", message: event.message };
      }
      return applyStreamingEvent(state, event);

    case "cancel_requested":
      if (event.type === "SSE_CANCELLED") return { status: "cancelled" };
      if (event.type === "SSE_ERROR") {
        return {
          status: "failed",
          code: event.code,
          stage: event.stage,
          message: event.message,
        };
      }
      if (event.type === "CELL_STARTED") {
        const nextCells = applyCellStarted(state.cells, event);
        const idx = nextCells.findIndex((c) => c.cell_id === event.cell_id);
        return { ...state, cells: nextCells, active_cell_index: idx };
      }
      if (event.type === "CELL_DONE") {
        return { ...state, cells: applyCellDone(state.cells, event) };
      }
      if (event.type === "AGENT_STARTED") {
        const nextCells = applyAgentStarted(state.cells, event);
        const idx = nextCells.findIndex((c) => c.cell_id === event.cell_id);
        return {
          ...state,
          cells: nextCells,
          active_cell_index: idx >= 0 ? idx : state.active_cell_index,
        };
      }
      if (event.type === "AGENT_SUBTASK_STARTED") {
        return { ...state, cells: applyAgentSubtaskStarted(state.cells, event) };
      }
      if (event.type === "AGENT_SUBTASK_PROGRESS") {
        return { ...state, cells: applyAgentSubtaskProgress(state.cells, event) };
      }
      if (event.type === "AGENT_SUBTASK_DONE") {
        return { ...state, cells: applyAgentSubtaskDone(state.cells, event) };
      }
      if (event.type === "AGENT_MESSAGE") {
        return { ...state, cells: applyAgentMessage(state.cells, event) };
      }
      if (event.type === "AGENT_DONE") {
        return { ...state, cells: applyAgentDone(state.cells, event) };
      }
      if (event.type === "AGENT_VERDICT") {
        return { ...state, cells: applyAgentVerdict(state.cells, event) };
      }
      if (event.type === "AGENT_REWRITE") {
        return { ...state, cells: applyAgentRewrite(state.cells, event) };
      }
      return state;

    case "recorded_replay": {
      if (event.type === "SSE_DONE_PERSISTED") {
        return { status: "tier1_redirect", reportId: event.reportId };
      }
      if (event.type === "SSE_DONE_INLINE") {
        return { status: "tier1_redirect", reportId: state.reportId };
      }
      return applyStreamingEvent(state, event);
    }

    case "opt_in_pending":
      if (event.type === "OPT_IN_SUBMITTED") {
        return { status: "opt_in_redirect", reportId: event.reportId };
      }
      if (event.type === "OPT_IN_DECLINED") {
        return {
          status: "opt_in_declined",
          reportInline: state.reportInline,
          fileName: state.fileName,
        };
      }
      if (event.type === "GONE") {
        return { status: "gone", message: event.message };
      }
      return state;

    case "tier1_redirect":
    case "opt_in_redirect":
    case "opt_in_declined":
    case "cancelled":
    case "failed":
    case "gone":
      return state;
  }
}
