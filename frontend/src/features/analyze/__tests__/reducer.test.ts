import { describe, expect, it, test } from "vitest";

import {
  analyzeReducer,
  initialState,
  type AnalyzeEvent,
  type AnalyzeState,
  type ProgressItem,
  type ReportResponse,
} from "../state";
import type { SseRecording } from "@/api/queries";

const FAKE_REPORT: ReportResponse = { report_id: "r1", job_id: null };

const makeStreaming = (overrides: Partial<Extract<AnalyzeState, { status: "streaming" }>> = {}): AnalyzeState => ({
  status: "streaming",
  jobId: "j1",
  stage: "parsing",
  stageLabel: "파싱 중",
  progress: [],
  itemsDone: null,
  itemsTotal: null,
  isCatchUpPending: false,
  cells: [],
  active_cell_index: null,
  prep_started_at: 0,
  prep_ended_at: null,
  prep_duration_ms: null,
  ...overrides,
});

describe("analyzeReducer — core transitions", () => {
  test("idle -> uploading on SUBMIT", () => {
    const fakeFile = new File(["x"], "x.pdf", { type: "application/pdf" });
    const next = analyzeReducer(initialState, {
      type: "SUBMIT",
      file: fakeFile,
      consent: true,
    });
    expect(next.status).toBe("uploading");
  });

  test("uploading -> tier1_fake on TIER1_HIT", () => {
    const uploading: AnalyzeState = {
      status: "uploading",
      controller: new AbortController(),
    };
    const next = analyzeReducer(uploading, {
      type: "TIER1_HIT",
      reportId: "rpt_1",
      report: FAKE_REPORT,
      fileName: "contract.pdf",
    });
    expect(next.status).toBe("tier1_fake");
    if (next.status === "tier1_fake") {
      expect(next.reportId).toBe("rpt_1");
      expect(next.reportInline).toEqual(FAKE_REPORT);
      expect(next.fileName).toBe("contract.pdf");
    }
  });

  test("uploading -> streaming on TIER2_ACCEPTED", () => {
    const uploading: AnalyzeState = {
      status: "uploading",
      controller: new AbortController(),
    };
    const next = analyzeReducer(uploading, {
      type: "TIER2_ACCEPTED",
      jobId: "j-99",
      fileName: "f.pdf",
    });
    expect(next.status).toBe("streaming");
    if (next.status === "streaming") {
      expect(next.jobId).toBe("j-99");
      expect(next.isCatchUpPending).toBe(true);
    }
  });

  test("uploading -> failed on UPLOAD_FAILED", () => {
    const uploading: AnalyzeState = {
      status: "uploading",
      controller: new AbortController(),
    };
    const next = analyzeReducer(uploading, {
      type: "UPLOAD_FAILED",
      code: "upstage_network_error",
      message: "오프라인",
    });
    expect(next.status).toBe("failed");
    if (next.status === "failed") {
      expect(next.code).toBe("upstage_network_error");
      expect(next.stage).toBeNull();
    }
  });

  test("streaming -> opt_in_redirect on SSE_DONE_PERSISTED", () => {
    const next = analyzeReducer(makeStreaming(), {
      type: "SSE_DONE_PERSISTED",
      reportId: "rpt_x",
    });
    expect(next.status).toBe("opt_in_redirect");
    if (next.status === "opt_in_redirect") {
      expect(next.reportId).toBe("rpt_x");
    }
  });

  test("streaming -> opt_in_pending on SSE_DONE_INLINE", () => {
    const completedAt = new Date("2026-05-13T12:00:00Z");
    const next = analyzeReducer(makeStreaming({ jobId: "j-7" }), {
      type: "SSE_DONE_INLINE",
      report: FAKE_REPORT,
      completedAt,
    });
    expect(next.status).toBe("opt_in_pending");
    if (next.status === "opt_in_pending") {
      expect(next.jobId).toBe("j-7");
      expect(next.completedAt).toEqual(completedAt);
      expect(next.fileName).toBeTruthy();
    }
  });

  test("streaming -> cancel_requested on CANCEL_CLICKED", () => {
    const next = analyzeReducer(makeStreaming(), { type: "CANCEL_CLICKED" });
    expect(next.status).toBe("cancel_requested");
  });

  test("streaming -> cancelled on SSE_CANCELLED", () => {
    const next = analyzeReducer(makeStreaming(), { type: "SSE_CANCELLED" });
    expect(next.status).toBe("cancelled");
  });

  test("streaming -> failed on SSE_ERROR", () => {
    const next = analyzeReducer(makeStreaming(), {
      type: "SSE_ERROR",
      code: "quota_exceeded",
      stage: "parsing",
      message: "한도 초과",
    });
    expect(next.status).toBe("failed");
  });

  test("streaming -> gone on GONE", () => {
    const next = analyzeReducer(makeStreaming(), {
      type: "GONE",
      message: "이미 만료",
    });
    expect(next.status).toBe("gone");
  });

  test("tier1_fake -> tier1_redirect on TIER1_FAKE_DONE", () => {
    const tier1Fake: AnalyzeState = {
      status: "tier1_fake",
      jobId: "",
      reportId: "rpt_a",
      reportInline: FAKE_REPORT,
      stage: "queued",
      stageLabel: "접수",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      fileName: "f.pdf",
      completedAt: new Date(),
    };
    const next = analyzeReducer(tier1Fake, { type: "TIER1_FAKE_DONE" });
    expect(next.status).toBe("tier1_redirect");
    if (next.status === "tier1_redirect") {
      expect(next.reportId).toBe("rpt_a");
    }
  });

  test("opt_in_pending -> opt_in_redirect on OPT_IN_SUBMITTED", () => {
    const optIn: AnalyzeState = {
      status: "opt_in_pending",
      jobId: "j",
      reportInline: FAKE_REPORT,
      fileName: "f",
      completedAt: new Date(),
    };
    const next = analyzeReducer(optIn, {
      type: "OPT_IN_SUBMITTED",
      reportId: "rpt_b",
    });
    expect(next.status).toBe("opt_in_redirect");
  });

  test("opt_in_pending -> opt_in_declined on OPT_IN_DECLINED", () => {
    const optIn: AnalyzeState = {
      status: "opt_in_pending",
      jobId: "j",
      reportInline: FAKE_REPORT,
      fileName: "f",
      completedAt: new Date(),
    };
    const next = analyzeReducer(optIn, { type: "OPT_IN_DECLINED" });
    expect(next.status).toBe("opt_in_declined");
  });
});

describe("analyzeReducer — progress merging", () => {
  test("SSE_PROGRESS with new item appends", () => {
    const incoming: ProgressItem = {
      id: "c1",
      label: "Clause 1",
      status: "running",
    };
    const next = analyzeReducer(makeStreaming(), {
      type: "SSE_PROGRESS",
      item: incoming,
      itemsDone: 0,
      itemsTotal: 1,
    });
    expect(next.status).toBe("streaming");
    if (next.status === "streaming") {
      expect(next.progress).toHaveLength(1);
      expect(next.progress[0]).toEqual(incoming);
      expect(next.isCatchUpPending).toBe(false);
    }
  });

  test("SSE_PROGRESS with existing id replaces", () => {
    const item: ProgressItem = { id: "c1", label: "L", status: "running" };
    const startState = makeStreaming({ progress: [item] });
    const updated: ProgressItem = { id: "c1", label: "L", status: "done" };
    const next = analyzeReducer(startState, {
      type: "SSE_PROGRESS",
      item: updated,
      itemsDone: 1,
      itemsTotal: 1,
    });
    if (next.status === "streaming") {
      expect(next.progress).toHaveLength(1);
      expect(next.progress[0]?.status).toBe("done");
    }
  });

  test("SSE_PROGRESS with null item only updates counts", () => {
    const next = analyzeReducer(makeStreaming(), {
      type: "SSE_PROGRESS",
      item: null,
      itemsDone: 3,
      itemsTotal: 10,
    });
    if (next.status === "streaming") {
      expect(next.progress).toEqual([]);
      expect(next.itemsDone).toBe(3);
      expect(next.itemsTotal).toBe(10);
    }
  });
});

describe("analyzeReducer — terminal states are idempotent", () => {
  const fakeFile = new File(["x"], "x.pdf");
  const allEvents: AnalyzeEvent[] = [
    { type: "SUBMIT", file: fakeFile, consent: true },
    { type: "SSE_CANCELLED" },
    { type: "TIER1_FAKE_DONE" },
    {
      type: "SSE_ERROR",
      code: "quota_exceeded",
      stage: null,
      message: "x",
    },
  ];

  const terminals: AnalyzeState[] = [
    { status: "tier1_redirect", reportId: "r" },
    { status: "opt_in_redirect", reportId: "r" },
    {
      status: "opt_in_declined",
      reportInline: FAKE_REPORT,
      fileName: "f",
    },
    { status: "cancelled" },
    {
      status: "failed",
      code: "internal_error",
      stage: null,
      message: "x",
    },
    { status: "gone", message: "x" },
  ];

  test.each(terminals)(
    "terminal $status ignores every event",
    (terminal) => {
      for (const ev of allEvents) {
        expect(analyzeReducer(terminal, ev)).toEqual(terminal);
      }
    },
  );
});

describe("analyzeReducer — unreachable transitions leave state intact", () => {
  test("idle ignores SSE events", () => {
    const next = analyzeReducer(initialState, {
      type: "SSE_STAGE",
      stage: "parsing",
      stageLabel: "x",
      now: 0,
    });
    expect(next).toBe(initialState);
  });

  test("cancel_requested ignores CANCEL_CLICKED", () => {
    const cr: AnalyzeState = {
      status: "cancel_requested",
      jobId: "j",
      stage: "parsing",
      stageLabel: "x",
      progress: [],
      isCatchUpPending: false,
      cells: [],
      active_cell_index: null,
      prep_started_at: 0,
      prep_ended_at: null,
      prep_duration_ms: null,
    };
    expect(analyzeReducer(cr, { type: "CANCEL_CLICKED" })).toBe(cr);
  });
});

function buildTransitionMatrix(): Record<string, Record<string, string>> {
  const fakeFile = new File(["x"], "x.pdf");
  const sampleStates: AnalyzeState[] = [
    { status: "idle" },
    { status: "uploading", controller: new AbortController() },
    {
      status: "tier1_fake",
      jobId: "",
      reportId: "r",
      reportInline: FAKE_REPORT,
      stage: "queued",
      stageLabel: "x",
      progress: [],
      itemsDone: null,
      itemsTotal: null,
      fileName: "f",
      completedAt: new Date(0),
    },
    { status: "tier1_redirect", reportId: "r" },
    makeStreaming(),
    {
      status: "cancel_requested",
      jobId: "j",
      stage: "parsing",
      stageLabel: "x",
      progress: [],
      isCatchUpPending: false,
      cells: [],
      active_cell_index: null,
      prep_started_at: 0,
      prep_ended_at: null,
      prep_duration_ms: null,
    },
    {
      status: "opt_in_pending",
      jobId: "j",
      reportInline: FAKE_REPORT,
      fileName: "f",
      completedAt: new Date(0),
    },
    { status: "opt_in_redirect", reportId: "r" },
    {
      status: "opt_in_declined",
      reportInline: FAKE_REPORT,
      fileName: "f",
    },
    { status: "cancelled" },
    {
      status: "failed",
      code: "internal_error",
      stage: null,
      message: "x",
    },
    { status: "gone", message: "x" },
  ];

  const events: AnalyzeEvent[] = [
    { type: "SUBMIT", file: fakeFile, consent: true },
    {
      type: "TIER1_HIT",
      reportId: "r",
      report: FAKE_REPORT,
      fileName: "f",
    },
    { type: "TIER2_ACCEPTED", jobId: "j", fileName: "f" },
    { type: "UPLOAD_FAILED", code: "internal_error", message: "x" },
    {
      type: "TIER1_FAKE_TICK",
      stage: "parsing",
      stageLabel: "x",
    },
    { type: "TIER1_FAKE_DONE" },
    { type: "SSE_STAGE", stage: "parsing", stageLabel: "x", now: 0 },
    {
      type: "SSE_PROGRESS",
      item: null,
      itemsDone: 1,
      itemsTotal: 2,
    },
    { type: "SSE_DONE_PERSISTED", reportId: "r" },
    {
      type: "SSE_DONE_INLINE",
      report: FAKE_REPORT,
      completedAt: new Date(0),
    },
    {
      type: "SSE_ERROR",
      code: "internal_error",
      stage: null,
      message: "x",
    },
    { type: "SSE_CANCELLED" },
    { type: "CANCEL_CLICKED" },
    { type: "OPT_IN_SUBMITTED", reportId: "r" },
    { type: "OPT_IN_DECLINED" },
    { type: "GONE", message: "x" },
  ];

  const matrix: Record<string, Record<string, string>> = {};
  for (const s of sampleStates) {
    matrix[s.status] = {};
    for (const ev of events) {
      matrix[s.status]![ev.type] = analyzeReducer(s, ev).status;
    }
  }
  return matrix;
}

describe("transition matrix snapshot", () => {
  test("12 status x 16 event matrix is stable", () => {
    expect(buildTransitionMatrix()).toMatchSnapshot();
  });
});

function streamingBase(): Extract<AnalyzeState, { status: "streaming" }> {
  return {
    status: "streaming",
    jobId: "j1",
    stage: "queued",
    stageLabel: "queued",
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
}

describe("analyzeReducer — cells / agents", () => {
  test("CELL_STARTED 는 cells 누적 + active_cell_index 갱신", () => {
    const s0 = streamingBase();
    const s1 = analyzeReducer(s0, {
      type: "CELL_STARTED",
      cell_id: "c1",
      cell_index: 0,
      title: "조항 1",
      clause_ref: "§1",
    });
    if (s1.status !== "streaming") throw new Error("status drift");
    expect(s1.cells).toHaveLength(1);
    expect(s1.active_cell_index).toBe(0);

    const s2 = analyzeReducer(s1, {
      type: "CELL_STARTED",
      cell_id: "c2",
      cell_index: 1,
      title: "조항 2",
      clause_ref: "§2",
    });
    if (s2.status !== "streaming") throw new Error("status drift");
    expect(s2.cells).toHaveLength(2);
    expect(s2.active_cell_index).toBe(1);
  });

  test("AGENT_MESSAGE 가 AGENT_DONE 보다 늦게 와도 reducer 가 둘 다 반영", () => {
    let s: AnalyzeState = streamingBase();
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    s = analyzeReducer(s, { type: "AGENT_STARTED", cell_id: "c1", agent_id: "a", started_at: 0 });
    s = analyzeReducer(s, { type: "AGENT_DONE", cell_id: "c1", agent_id: "a", duration_ms: 1000, status: "ok" });
    s = analyzeReducer(s, { type: "AGENT_MESSAGE", cell_id: "c1", agent_id: "a", body: { x: 1 }, ts: 1 });
    if (s.status !== "streaming") throw new Error("status drift");
    const a = s.cells[0]!.agents.a;
    expect(a.status).toBe("done");
    expect(a.message).toEqual({ x: 1 });
  });

  test("SSE_STAGE 가 PREP → DISPLAYED 전환 시 prep_ended_at + prep_duration_ms 갱신", () => {
    const s0: AnalyzeState = { ...streamingBase(), stage: "queued", prep_started_at: 1000 };
    const s1 = analyzeReducer(s0, {
      type: "SSE_STAGE",
      stage: "parsing",
      stageLabel: "parsing",
      now: 1200,
    });
    if (s1.status !== "streaming") throw new Error("status drift");
    expect(s1.prep_ended_at).toBe(1200);
    expect(s1.prep_duration_ms).toBe(200);
  });

  test("CELL_DONE 는 cell.status='done', active_cell_index 는 유지", () => {
    let s: AnalyzeState = streamingBase();
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    s = analyzeReducer(s, { type: "CELL_DONE", cell_id: "c1" });
    if (s.status !== "streaming") throw new Error("status drift");
    expect(s.cells[0]!.status).toBe("done");
    expect(s.active_cell_index).toBe(0);
  });

  test("AGENT_STARTED 는 active_cell_index 를 작업 중인 cell 로 되돌린다", () => {
    let s: AnalyzeState = streamingBase();
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c2", cell_index: 1, title: "t", clause_ref: "r" });
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c3", cell_index: 2, title: "t", clause_ref: "r" });
    if (s.status !== "streaming") throw new Error("status drift");
    expect(s.active_cell_index).toBe(2);
    s = analyzeReducer(s, { type: "AGENT_STARTED", cell_id: "c1", agent_id: "verifier", started_at: 0 });
    if (s.status !== "streaming") throw new Error("status drift");
    expect(s.active_cell_index).toBe(0);
  });

  test("AGENT_STARTED 의 cell_id 가 미지의 cell 이면 active_cell_index 유지", () => {
    let s: AnalyzeState = streamingBase();
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    s = analyzeReducer(s, { type: "AGENT_STARTED", cell_id: "unknown", agent_id: "verifier", started_at: 0 });
    if (s.status !== "streaming") throw new Error("status drift");
    expect(s.active_cell_index).toBe(0);
  });

  test("AGENT_SUBTASK_PROGRESS 는 current/total 갱신", () => {
    let s: AnalyzeState = streamingBase();
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    s = analyzeReducer(s, { type: "AGENT_STARTED", cell_id: "c1", agent_id: "verifier", started_at: 0 });
    s = analyzeReducer(s, {
      type: "AGENT_SUBTASK_STARTED",
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      label: "스캔",
    });
    s = analyzeReducer(s, {
      type: "AGENT_SUBTASK_PROGRESS",
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      current: 2,
      total: 7,
    });
    if (s.status !== "streaming") throw new Error("status drift");
    const sub = s.cells[0]!.agents.verifier.subtasks[0];
    expect(sub?.current).toBe(2);
    expect(sub?.total).toBe(7);
    expect(sub?.status).toBe("running");
  });

  test("AGENT_VERDICT appends a verify turn to the cell", () => {
    let s: AnalyzeState = streamingBase();
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "제1조", clause_ref: "§1" });
    s = analyzeReducer(s, { type: "AGENT_VERDICT", cell_id: "c1", verdict: "pass", flags: [] });
    if (s.status !== "streaming") throw new Error("expected streaming");
    expect(s.cells[0]!.loop_turns.at(-1)).toEqual({
      role: "verify",
      agent_id: "verifier",
      verdict: "pass",
      flags: [],
    });
  });

  test("AGENT_REWRITE sets pending_rewrite", () => {
    let s: AnalyzeState = streamingBase();
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "제1조", clause_ref: "§1" });
    s = analyzeReducer(s, { type: "AGENT_REWRITE", cell_id: "c1", attempt: 1 });
    if (s.status !== "streaming") throw new Error("expected streaming");
    expect(s.cells[0]!.pending_rewrite).toBe(true);
    expect(s.cells[0]!.rewrite_attempts).toBe(1);
  });
});

describe("recorded_replay state", () => {
  const baseRecorded: AnalyzeState = {
    status: "recorded_replay",
    sampleId: "sample-A",
    reportId: "r-1",
    fileName: "샘플",
    recording: { captured_at: new Date().toISOString(), duration_ms: 1000, events: [] } as SseRecording,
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

  it("CELL_STARTED 가 streaming 과 동일하게 처리됨", () => {
    const next = analyzeReducer(baseRecorded, {
      type: "CELL_STARTED",
      cell_id: "c1",
      cell_index: 0,
      title: "제1조",
      clause_ref: "1",
    });
    expect(next.status).toBe("recorded_replay");
    if (next.status === "recorded_replay") {
      expect(next.cells.length).toBe(1);
      expect(next.active_cell_index).toBe(0);
    }
  });

  it("SSE_DONE_PERSISTED 가 tier1_redirect 로 전이", () => {
    const next = analyzeReducer(baseRecorded, {
      type: "SSE_DONE_PERSISTED",
      reportId: "r-1",
    });
    expect(next.status).toBe("tier1_redirect");
    if (next.status === "tier1_redirect") {
      expect(next.reportId).toBe("r-1");
    }
  });
});
