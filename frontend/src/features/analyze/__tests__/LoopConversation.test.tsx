import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { LoopConversation } from "../LoopConversation";
import type { AgentSlice, CellSlice, LoopTurn } from "../agentState";

function cell(turns: LoopTurn[], agents: Partial<Record<keyof CellSlice["agents"], AgentSlice>> = {}): CellSlice {
  const blank: AgentSlice = { status: "done", subtasks: [] };
  return {
    cell_id: "c1",
    cell_index: 0,
    title: "제2조",
    clause_ref: "§2",
    status: "running",
    agents: {
      a: { ...blank, ...agents.a },
      b: { ...blank, ...agents.b },
      judge: { ...blank, ...agents.judge },
      verifier: { ...blank, ...agents.verifier },
    },
    loop_turns: turns,
    pending_rewrite: false,
    rewrite_attempts: 0,
  };
}

describe("LoopConversation", () => {
  test("renders role tags and human-readable body, never raw JSON", () => {
    const turns: LoopTurn[] = [
      { role: "act", agent_id: "a", body: { diff: "표준과 차이 있음", rationale: "..." } },
      { role: "judge", agent_id: "judge", body: { summary: "확인 필요", recommendation: "변호사 상담" } },
      { role: "verify", agent_id: "verifier", verdict: "pass", flags: [] },
    ];
    const { container } = render(<LoopConversation cell={cell(turns)} />);
    const text = container.textContent ?? "";
    expect(text).toContain("행동");
    expect(text).toContain("판단");
    expect(text).toContain("검증");
    expect(text).toContain("표준과 차이 있음");
    expect(text).toContain("확인 필요");
    expect(text).not.toContain("{");
    expect(text).not.toContain("rationale");
  });

  test("shows improve divider before an improve turn and a rewrite verdict badge", () => {
    const turns: LoopTurn[] = [
      { role: "judge", agent_id: "judge", body: { summary: "초안" } },
      { role: "verify", agent_id: "verifier", verdict: "rewrite", flags: ["단정 표현"] },
      { role: "improve", agent_id: "judge", body: { summary: "재작성본" } },
    ];
    const { container } = render(<LoopConversation cell={cell(turns)} />);
    expect(container.querySelector(".loop-improve-divider")).not.toBeNull();
    expect(container.querySelector(".loop-verdict.rw")).not.toBeNull();
    expect((container.textContent ?? "")).toContain("개선");
  });

  test("shows RAG count for act turns and elapsed timing for judge turns", () => {
    const turns: LoopTurn[] = [
      { role: "act", agent_id: "a", body: { diff: "차이" } },
      { role: "judge", agent_id: "judge", body: { summary: "초안" } },
    ];
    const { container } = render(
      <LoopConversation
        cell={cell(turns, {
          a: { status: "done", subtasks: [
            { id: "s1", label: "검색", status: "done" },
            { id: "s2", label: "검색", status: "done" },
          ] },
          judge: { status: "done", subtasks: [], duration_ms: 1900 },
        })}
      />,
    );
    const text = container.textContent ?? "";
    expect(text).toContain("RAG 2회");
    expect(text).toContain("+1.9s");
  });

  test("labels the judge role as 초안 for a judge turn and 재작성 for an improve turn", () => {
    const turns: LoopTurn[] = [
      { role: "judge", agent_id: "judge", body: { summary: "초안 본문" } },
      { role: "improve", agent_id: "judge", body: { summary: "재작성 본문" } },
    ];
    const roles = [
      ...render(<LoopConversation cell={cell(turns)} />).container.querySelectorAll(".bubble-role"),
    ].map((el) => el.textContent);
    expect(roles).toContain("초안");
    expect(roles).toContain("재작성");
  });
});
