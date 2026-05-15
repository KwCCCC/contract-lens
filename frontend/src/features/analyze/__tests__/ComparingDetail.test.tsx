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

  test("완료 조항은 '검토 완료' 라벨로 표시", () => {
    const done = cell({
      cell_id: "d", title: "제7조", status: "done", rewrite_attempts: 1,
      agents: {
        a: { status: "done", subtasks: [] },
        b: { status: "done", subtasks: [] },
        judge: { status: "done", subtasks: [] },
        verifier: { status: "done", subtasks: [] },
      },
      loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }],
    });
    const text = render(<ComparingDetail cells={[done]} itemsDone={1} itemsTotal={1} />)
      .container.textContent ?? "";
    expect(text).toContain("제7조");
    expect(text).toContain("검토 완료");
    expect(text).not.toContain("재작성");
  });

  test("완료 4개 초과 시 오래된 항목은 접고 '외 N개 완료' 요약", () => {
    const sixDoneCells = [1, 2, 3, 4, 5, 6].map((n) =>
      cell({
        cell_id: `d${n}`,
        cell_index: n - 1,
        title: `제${n}조`,
        status: "done",
        loop_turns: [{ role: "verify", agent_id: "verifier", verdict: "pass", flags: [] }],
      }),
    );
    const text = render(
      <ComparingDetail cells={sixDoneCells} itemsDone={6} itemsTotal={6} />,
    ).container.textContent ?? "";
    expect(text).toContain("외");
    expect(text).toContain("완료");
    expect(text).toContain("외 2개 완료");
    expect(text).toContain("제6조");
    expect(text).not.toContain("제1조");
  });

  test("agent 단위 실패가 있는 완료 조항은 '검토 실패' 회색 배지", () => {
    const failedCell = cell({
      cell_id: "f", title: "제9조", status: "done",
      agents: {
        a: { status: "failed", subtasks: [] },
        b: { status: "done", subtasks: [] },
        judge: { status: "pending", subtasks: [] },
        verifier: { status: "pending", subtasks: [] },
      },
    });
    const { container } = render(
      <ComparingDetail cells={[failedCell]} itemsDone={1} itemsTotal={1} />,
    );
    expect(container.textContent ?? "").toContain("검토 실패");
    const badge = Array.from(container.querySelectorAll("span")).find(
      (el) => el.textContent === "검토 실패",
    );
    expect(badge?.className).toContain("text-ink-500");
    expect(badge?.className).not.toContain("text-risk-red");
  });

  test("verifier verdict=fail 이지만 agents 가 다 ok 인 셀은 '검토 완료' 초록 배지 (가드 흡수)", () => {
    const guardedCell = cell({
      cell_id: "g", title: "제10조", status: "done",
      agents: {
        a: { status: "done", subtasks: [] },
        b: { status: "done", subtasks: [] },
        judge: { status: "done", subtasks: [] },
        verifier: { status: "done", subtasks: [] },
      },
      loop_turns: [
        { role: "verify", agent_id: "verifier", verdict: "fail", flags: ["판례 인용 부재"] },
      ],
    });
    const { container } = render(
      <ComparingDetail cells={[guardedCell]} itemsDone={1} itemsTotal={1} />,
    );
    const badge = Array.from(container.querySelectorAll("span")).find(
      (el) => el.textContent === "검토 완료",
    );
    expect(badge).toBeDefined();
    expect(badge?.className).toContain("text-risk-green");
  });
});
