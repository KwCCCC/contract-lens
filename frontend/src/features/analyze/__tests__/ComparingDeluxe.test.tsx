import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";

import { ComparingDeluxe } from "../ComparingDeluxe";
import { emptyAgentSlice, type AgentSlice, type CellSlice } from "../agentState";

function cell(i: number, status: CellSlice["status"] = "running"): CellSlice {
  return {
    cell_id: `c${i}`,
    cell_index: i,
    title: `cell ${i}`,
    clause_ref: `§${i}`,
    status,
    agents: emptyAgentSlice(),
  };
}

function cellWith(
  mutator: (agents: Record<"a" | "b" | "judge" | "verifier", AgentSlice>) => Record<
    "a" | "b" | "judge" | "verifier",
    AgentSlice
  >,
  i = 0,
): CellSlice {
  const base = cell(i);
  return { ...base, agents: mutator(base.agents) };
}

afterEach(() => {
  vi.useRealTimers();
});

describe("ComparingDeluxe", () => {
  test("cells 빈 배열 + !isCatchUpPending → DeluxeReconnectingPlaceholder 노출", () => {
    render(<ComparingDeluxe cells={[]} activeIndex={null} isCatchUpPending={false} />);
    expect(screen.getByTestId("deluxe-reconnecting")).toBeInTheDocument();
    expect(screen.queryByTestId("topology-svg")).toBeNull();
  });

  test("cells 빈 배열 + isCatchUpPending → null (상위 reconnecting screen 이 처리)", () => {
    const { container } = render(
      <ComparingDeluxe cells={[]} activeIndex={null} isCatchUpPending={true} />,
    );
    expect(container.firstChild).toBeNull();
  });

  test("cells 있음 → topology + cell pager + chat stream 모두 노출", () => {
    render(
      <ComparingDeluxe
        cells={[cell(0), cell(1)]}
        activeIndex={1}
        isCatchUpPending={false}
      />,
    );
    expect(screen.getByTestId("topology-svg")).toBeInTheDocument();
    expect(screen.getByTestId("cell-pager")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-a")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-b")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-judge")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-verifier")).toBeInTheDocument();
    expect(screen.queryByTestId("deluxe-reconnecting")).toBeNull();
  });

  test("최초 mount 시 deluxe-enter 클래스 부여", () => {
    render(<ComparingDeluxe cells={[cell(0)]} activeIndex={0} isCatchUpPending={false} />);
    expect(screen.getByTestId("comparing-deluxe")).toHaveClass("deluxe-enter");
  });

  test("DeluxeFoot — 4 agent harness 텍스트 노출", () => {
    render(<ComparingDeluxe cells={[cell(0)]} activeIndex={0} isCatchUpPending={false} />);
    const foot = screen.getByTestId("deluxe-foot");
    expect(foot).toHaveTextContent(/4 agent harness/);
  });

  test("DeluxeFoot 의 tool calls 가 subtask label 안 'tool' 포함 행 수", () => {
    const cells = [
      cellWith((a) => ({
        ...a,
        b: {
          ...a.b,
          subtasks: [
            { id: "s1", label: "tool · search_case_law", status: "done", duration_ms: 1000 },
          ],
        },
      })),
    ];
    render(<ComparingDeluxe cells={cells} activeIndex={0} isCatchUpPending={false} />);
    expect(screen.getByText(/tool calls 1/)).toBeInTheDocument();
  });

  test("DeluxeFoot 의 verifier state 가 status 반영", () => {
    const cells = [
      cellWith((a) => ({ ...a, verifier: { ...a.verifier, status: "running" } })),
    ];
    render(<ComparingDeluxe cells={cells} activeIndex={0} isCatchUpPending={false} />);
    expect(screen.getByText(/verifier running/)).toBeInTheDocument();
  });

  test("DeluxeFoot 의 elapsed 표기 (started_at 으로부터)", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2026, 0, 1, 0, 0, 5));
    const start = new Date(2026, 0, 1, 0, 0, 0).getTime();
    const cells = [
      cellWith((a) => ({
        ...a,
        a: { ...a.a, status: "running", started_at: start },
      })),
    ];
    render(<ComparingDeluxe cells={cells} activeIndex={0} isCatchUpPending={false} />);
    const foot = screen.getByTestId("deluxe-foot");
    expect(foot).toHaveTextContent(/5\.0s/);
  });

  test("DeluxeFoot 의 위탁 고지 텍스트", () => {
    render(<ComparingDeluxe cells={[cell(0)]} activeIndex={0} isCatchUpPending={false} />);
    expect(screen.getByText(/위탁 고지 · Upstage AI 송신 중/)).toBeInTheDocument();
  });
});
