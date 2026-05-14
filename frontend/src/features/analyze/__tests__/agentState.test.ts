import { describe, expect, test } from "vitest";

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
  emptyAgentSlice,
} from "../agentState";
import type { CellSlice } from "../agentState";

describe("agentState helpers", () => {
  test("emptyAgentSlice 는 모든 agent 가 pending", () => {
    const slice = emptyAgentSlice();
    expect(slice.a.status).toBe("pending");
    expect(slice.b.status).toBe("pending");
    expect(slice.judge.status).toBe("pending");
    expect(slice.verifier.status).toBe("pending");
    expect(slice.a.subtasks).toEqual([]);
  });

  test("applyCellStarted 는 새 cell 추가", () => {
    const cells = applyCellStarted([], {
      cell_id: "c1",
      cell_index: 0,
      title: "주 52시간 초과",
      clause_ref: "§6 · 근로시간",
    });
    expect(cells).toHaveLength(1);
    expect(cells[0]?.cell_id).toBe("c1");
    expect(cells[0]?.status).toBe("running");
    expect(cells[0]?.agents.a.status).toBe("pending");
  });

  test("applyCellStarted 가 중복 cell_id 면 기존 유지", () => {
    const initial: CellSlice[] = [
      {
        cell_id: "c1",
        cell_index: 0,
        title: "주 52시간 초과",
        clause_ref: "§6",
        status: "running",
        agents: emptyAgentSlice(),
        loop_turns: [],
        pending_rewrite: false,
        rewrite_attempts: 0,
      },
    ];
    const after = applyCellStarted(initial, {
      cell_id: "c1",
      cell_index: 0,
      title: "다른 제목",
      clause_ref: "§9",
    });
    expect(after).toHaveLength(1);
    expect(after[0]?.title).toBe("주 52시간 초과");
  });

  test("applyAgentStarted 는 해당 cell 의 agent status 를 running 으로", () => {
    const initial = applyCellStarted([], {
      cell_id: "c1",
      cell_index: 0,
      title: "t",
      clause_ref: "r",
    });
    const after = applyAgentStarted(initial, {
      cell_id: "c1",
      agent_id: "a",
      started_at: 1000,
    });
    expect(after[0]?.agents.a.status).toBe("running");
    expect(after[0]?.agents.a.started_at).toBe(1000);
  });

  test("applyAgentSubtaskStarted 는 subtask 추가, running 상태", () => {
    let cells = applyCellStarted([], {
      cell_id: "c1",
      cell_index: 0,
      title: "t",
      clause_ref: "r",
    });
    cells = applyAgentStarted(cells, { cell_id: "c1", agent_id: "verifier", started_at: 0 });
    cells = applyAgentSubtaskStarted(cells, {
      cell_id: "c1",
      agent_id: "verifier",
      subtask_id: "scan_terms",
      label: "금지 단어 사전 로드",
    });
    const subs = cells[0]?.agents.verifier.subtasks;
    expect(subs).toHaveLength(1);
    expect(subs?.[0]?.id).toBe("scan_terms");
    expect(subs?.[0]?.status).toBe("running");
  });

  test("applyAgentSubtaskDone 는 같은 subtask_id 의 status='done' + duration_ms 채움", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyAgentStarted(cells, { cell_id: "c1", agent_id: "verifier", started_at: 0 });
    cells = applyAgentSubtaskStarted(cells, {
      cell_id: "c1", agent_id: "verifier", subtask_id: "scan_terms", label: "x",
    });
    cells = applyAgentSubtaskDone(cells, {
      cell_id: "c1", agent_id: "verifier", subtask_id: "scan_terms", duration_ms: 420,
    });
    const sub = cells[0]?.agents.verifier.subtasks[0];
    expect(sub?.status).toBe("done");
    expect(sub?.duration_ms).toBe(420);
  });

  test("applyAgentSubtaskProgress 는 current/total 만 set", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyAgentStarted(cells, { cell_id: "c1", agent_id: "verifier", started_at: 0 });
    cells = applyAgentSubtaskStarted(cells, {
      cell_id: "c1", agent_id: "verifier", subtask_id: "scan_terms", label: "x",
    });
    cells = applyAgentSubtaskProgress(cells, {
      cell_id: "c1", agent_id: "verifier", subtask_id: "scan_terms", current: 3, total: 5,
    });
    const sub = cells[0]?.agents.verifier.subtasks[0];
    expect(sub?.current).toBe(3);
    expect(sub?.total).toBe(5);
    expect(sub?.status).toBe("running");
  });

  test("applyAgentMessage 는 message 필드를 set", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyAgentMessage(cells, {
      cell_id: "c1",
      agent_id: "judge",
      body: { summary: "차이 있음" },
      ts: 12345,
    });
    expect(cells[0]?.agents.judge.message).toEqual({ summary: "차이 있음" });
  });

  test("applyAgentDone 는 status='done' + duration_ms (status=ok 일 때)", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyAgentDone(cells, {
      cell_id: "c1", agent_id: "a", duration_ms: 5000, status: "ok",
    });
    expect(cells[0]?.agents.a.status).toBe("done");
    expect(cells[0]?.agents.a.duration_ms).toBe(5000);
  });

  test("applyAgentDone 의 status=failed 면 'failed' 로 mark", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyAgentDone(cells, {
      cell_id: "c1", agent_id: "b", duration_ms: 1000, status: "failed",
    });
    expect(cells[0]?.agents.b.status).toBe("failed");
  });

  test("applyCellDone 는 해당 cell 의 status='done'", () => {
    let cells = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    cells = applyCellDone(cells, { cell_id: "c1" });
    expect(cells[0]?.status).toBe("done");
  });

  test("unknown cell_id 에 대한 action 은 무시 (cells 배열 그대로)", () => {
    const initial = applyCellStarted([], { cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    const after = applyAgentStarted(initial, {
      cell_id: "c-missing", agent_id: "a", started_at: 1,
    });
    expect(after).toBe(initial);
  });
});

describe("loop turns", () => {
  const base = applyCellStarted([], {
    cell_id: "c1", cell_index: 0, title: "제1조", clause_ref: "§1",
  });

  test("applyCellStarted seeds loop fields", () => {
    expect(base[0]!.loop_turns).toEqual([]);
    expect(base[0]!.pending_rewrite).toBe(false);
    expect(base[0]!.rewrite_attempts).toBe(0);
  });

  test("agent a message → act turn", () => {
    const next = applyAgentMessage(base, { cell_id: "c1", agent_id: "a", body: { diff: "x" }, ts: 0 });
    expect(next[0]!.loop_turns).toEqual([{ role: "act", agent_id: "a", body: { diff: "x" } }]);
  });

  test("judge message → judge turn; after rewrite → improve turn", () => {
    let s = applyAgentMessage(base, { cell_id: "c1", agent_id: "judge", body: { summary: "초안" }, ts: 0 });
    expect(s[0]!.loop_turns.at(-1)).toEqual({ role: "judge", agent_id: "judge", body: { summary: "초안" } });
    s = applyAgentRewrite(s, { cell_id: "c1", attempt: 1 });
    expect(s[0]!.pending_rewrite).toBe(true);
    expect(s[0]!.rewrite_attempts).toBe(1);
    s = applyAgentMessage(s, { cell_id: "c1", agent_id: "judge", body: { summary: "재작성" }, ts: 0 });
    expect(s[0]!.loop_turns.at(-1)).toEqual({ role: "improve", agent_id: "judge", body: { summary: "재작성" } });
    expect(s[0]!.pending_rewrite).toBe(false);
  });

  test("verdict → verify turn; verifier message does not add a turn", () => {
    let s = applyAgentMessage(base, { cell_id: "c1", agent_id: "verifier", body: { verdict: "pass" }, ts: 0 });
    expect(s[0]!.loop_turns).toEqual([]);
    s = applyAgentVerdict(s, { cell_id: "c1", verdict: "pass", flags: [] });
    expect(s[0]!.loop_turns.at(-1)).toEqual({ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] });
  });
});
