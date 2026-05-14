import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { LoopConversation } from "../LoopConversation";
import type { LoopTurn } from "../agentState";

describe("LoopConversation", () => {
  test("renders role tags and human-readable body, never raw JSON", () => {
    const turns: LoopTurn[] = [
      { role: "act", agent_id: "a", body: { diff: "표준과 차이 있음", rationale: "..." } },
      { role: "judge", agent_id: "judge", body: { summary: "확인 필요", recommendation: "변호사 상담" } },
      { role: "verify", agent_id: "verifier", verdict: "pass", flags: [] },
    ];
    const { container } = render(<LoopConversation turns={turns} />);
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
    const { container } = render(<LoopConversation turns={turns} />);
    expect(container.querySelector(".loop-improve-divider")).not.toBeNull();
    expect(container.querySelector(".loop-verdict.rw")).not.toBeNull();
    expect((container.textContent ?? "")).toContain("개선");
  });
});
