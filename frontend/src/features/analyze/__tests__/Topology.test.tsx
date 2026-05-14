import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { Topology } from "../Topology";
import type { AgentId, AgentSlice, CellSlice } from "../agentState";
import { emptyAgentSlice } from "../agentState";

function cellWith(stateFn: (agents: Record<AgentId, AgentSlice>) => Record<AgentId, AgentSlice>): CellSlice {
  return {
    cell_id: "c1",
    cell_index: 0,
    title: "t",
    clause_ref: "r",
    status: "running",
    agents: stateFn(emptyAgentSlice()),
  };
}

describe("Topology", () => {
  test("4 agent node + 3 edge 렌더 (모두 pending 시작)", () => {
    render(<Topology cell={cellWith((a) => a)} />);
    const svg = screen.getByTestId("topology-svg");
    expect(svg).toBeInTheDocument();
    expect(svg.getAttribute("viewBox")).toBe("0 0 800 220");
    expect(screen.getByTestId("topology-node-a")).toHaveAttribute("data-state", "pending");
    expect(screen.getByTestId("topology-node-b")).toHaveAttribute("data-state", "pending");
    expect(screen.getByTestId("topology-node-judge")).toHaveAttribute("data-state", "pending");
    expect(screen.getByTestId("topology-node-verifier")).toHaveAttribute("data-state", "pending");
    expect(screen.getAllByTestId(/^topology-edge-/)).toHaveLength(3);
  });

  test("agent state 가 className 으로 반영", () => {
    render(
      <Topology
        cell={cellWith((a) => ({
          ...a,
          a: { ...a.a, status: "done" },
          b: { ...a.b, status: "running" },
          judge: { ...a.judge, status: "pending" },
          verifier: { ...a.verifier, status: "pending" },
        }))}
      />,
    );
    expect(screen.getByTestId("topology-node-a")).toHaveAttribute("data-state", "done");
    expect(screen.getByTestId("topology-node-b")).toHaveAttribute("data-state", "running");
  });

  test("Judge done 시 signature class 추가", () => {
    render(
      <Topology
        cell={cellWith((a) => ({
          ...a,
          judge: { ...a.judge, status: "done" },
        }))}
      />,
    );
    const judge = screen.getByTestId("topology-node-judge");
    expect(judge).toHaveAttribute("data-state", "done");
    expect(judge.getAttribute("class")).toContain("judge");
  });

  test("edge state: from done + to running = inflight", () => {
    render(
      <Topology
        cell={cellWith((a) => ({
          ...a,
          judge: { ...a.judge, status: "done" },
          verifier: { ...a.verifier, status: "running" },
        }))}
      />,
    );
    expect(screen.getByTestId("topology-edge-judge-verifier")).toHaveAttribute("data-state", "inflight");
  });
});
