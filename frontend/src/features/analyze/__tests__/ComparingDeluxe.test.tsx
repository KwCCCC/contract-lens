import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ComparingDeluxe } from "../ComparingDeluxe";
import { emptyAgentSlice, type CellSlice } from "../agentState";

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

describe("ComparingDeluxe", () => {
  test("cells 빈 배열 + !isCatchUpPending → DeluxeReconnectingPlaceholder 노출", () => {
    render(<ComparingDeluxe cells={[]} activeIndex={null} isCatchUpPending={false} />);
    expect(screen.getByTestId("deluxe-reconnecting")).toBeInTheDocument();
    expect(screen.queryByTestId("topology-svg")).toBeNull();
  });

  test("cells 빈 배열 + isCatchUpPending → null (상위 reconnecting screen 이 처리)", () => {
    const { container } = render(<ComparingDeluxe cells={[]} activeIndex={null} isCatchUpPending={true} />);
    expect(container.firstChild).toBeNull();
  });

  test("cells 있음 → topology + cell pager + chat stream 모두 노출", () => {
    render(<ComparingDeluxe cells={[cell(0), cell(1)]} activeIndex={1} isCatchUpPending={false} />);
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

  test("DeluxeFoot — agent 수 / elapsed / upstage 위탁 고지", () => {
    render(<ComparingDeluxe cells={[cell(0)]} activeIndex={0} isCatchUpPending={false} />);
    const foot = screen.getByTestId("deluxe-foot");
    expect(foot).toHaveTextContent(/4 agent/);
    expect(foot).toHaveTextContent(/Upstage/);
  });
});
