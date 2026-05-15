import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { emptyAgentSlice, type CellSlice } from "../agentState";
import { ClauseTrace } from "../ClauseTrace";

function inflightCell(): CellSlice {
  const agents = emptyAgentSlice();
  agents.a = { status: "done", subtasks: [], duration_ms: 1200, message: { summary: "표준계약서엔 위약금 예정 조항이 없습니다" } };
  agents.b = { status: "running", subtasks: [] };
  return {
    cell_id: "c-8",
    cell_index: 7,
    title: "제8조 — 위약금 예정 조항",
    clause_ref: "",
    status: "running",
    agents,
    loop_turns: [],
    pending_rewrite: false,
    rewrite_attempts: 0,
  };
}

describe("ClauseTrace", () => {
  test("조항 제목과 4개 에이전트 행을 렌더", () => {
    const { container, getByTestId } = render(<ClauseTrace cell={inflightCell()} />);
    expect(getByTestId("clause-trace-c-8")).toBeInTheDocument();
    expect(container.querySelectorAll("[data-testid='agent-row']")).toHaveLength(4);
    const text = container.textContent ?? "";
    expect(text).toContain("제8조 — 위약금 예정 조항");
    expect(text).toContain("기준 검토 에이전트");
    expect(text).toContain("분석 내용 검증 에이전트");
  });

  test("완료 에이전트의 실제 출력 텍스트를 렌더", () => {
    const text = render(<ClauseTrace cell={inflightCell()} />).container.textContent ?? "";
    expect(text).toContain("표준계약서엔 위약금 예정 조항이 없습니다");
  });

  test("raw JSON 을 노출하지 않음", () => {
    const cell = inflightCell();
    cell.agents.judge = { status: "done", subtasks: [], message: { unknown_field: { nested: 1 } } };
    const text = render(<ClauseTrace cell={cell} />).container.textContent ?? "";
    expect(text).not.toContain("unknown_field");
    expect(text).not.toContain("nested");
  });
});
