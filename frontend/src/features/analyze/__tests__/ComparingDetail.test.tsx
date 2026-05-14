import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { emptyAgentSlice, type CellSlice } from "../agentState";
import { ComparingDetail } from "../stages/ComparingDetail";

function cell(over: Partial<CellSlice>): CellSlice {
  return {
    cell_id: "c1",
    cell_index: 0,
    title: "제1조",
    clause_ref: "",
    status: "running",
    agents: emptyAgentSlice(),
    loop_turns: [],
    pending_rewrite: false,
    rewrite_attempts: 0,
    ...over,
  };
}

describe("ComparingDetail", () => {
  test("cells=[] 이면 fallback — 진행률만, 섹션 없음", () => {
    const { queryByTestId, container } = render(
      <ComparingDetail cells={[]} itemsDone={0} itemsTotal={12} />,
    );
    expect(queryByTestId("comparing-section-inflight")).toBeNull();
    expect(container.textContent).toContain("12");
  });

  test("완료/검토 중/대기 3섹션으로 분리 렌더", () => {
    const done = cell({ cell_id: "d", title: "제6조", status: "done",
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }] });
    const inflight = cell({ cell_id: "i", title: "제8조",
      agents: { ...emptyAgentSlice(), a: { status: "running", subtasks: [] } } });
    const queued = cell({ cell_id: "q", title: "제11조" });
    const { getByTestId } = render(
      <ComparingDetail cells={[done, inflight, queued]} itemsDone={1} itemsTotal={3} />,
    );
    expect(getByTestId("comparing-section-done")).toBeInTheDocument();
    expect(getByTestId("comparing-section-inflight")).toBeInTheDocument();
    expect(getByTestId("comparing-section-queued")).toBeInTheDocument();
    expect(getByTestId("clause-trace-i")).toBeInTheDocument();
  });

  test("완료 조항은 판정 배지와 함께", () => {
    const done = cell({ cell_id: "d", title: "제7조", status: "done", rewrite_attempts: 1,
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }] });
    const text = render(<ComparingDetail cells={[done]} itemsDone={1} itemsTotal={1} />)
      .container.textContent ?? "";
    expect(text).toContain("제7조");
    expect(text).toContain("재작성 1회 → 통과");
  });
});
