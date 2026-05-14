import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { Topology } from "../Topology";
import type { AgentId, AgentSlice, CellSlice } from "../agentState";
import { emptyAgentSlice } from "../agentState";

function makeCell(): CellSlice {
  return {
    cell_id: "c1",
    cell_index: 0,
    title: "t",
    clause_ref: "r",
    status: "running",
    agents: emptyAgentSlice(),
  };
}

function cellWith(mutator: (a: Record<AgentId, AgentSlice>) => Record<AgentId, AgentSlice>): CellSlice {
  const base = makeCell();
  return { ...base, agents: mutator(base.agents) };
}

describe("Topology", () => {
  test("4 agent node + 3 edge 렌더 (모두 pending 시작)", () => {
    render(<Topology cell={makeCell()} activeIdx={0} cellTotal={1} elapsedSec={0} />);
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
        activeIdx={0}
        cellTotal={1}
        elapsedSec={0}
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
        activeIdx={0}
        cellTotal={1}
        elapsedSec={0}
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
        activeIdx={0}
        cellTotal={1}
        elapsedSec={0}
      />,
    );
    expect(screen.getByTestId("topology-edge-judge-verifier")).toHaveAttribute("data-state", "inflight");
  });

  test("topology-head 에 'cell N of M' 표기", () => {
    render(<Topology cell={makeCell()} activeIdx={1} cellTotal={5} elapsedSec={18.1} />);
    expect(screen.getByText(/cell 2 of 5/)).toBeInTheDocument();
    expect(screen.getByText(/18\.1s/)).toBeInTheDocument();
  });

  test("running agent 의 halo r1/r2 SVG circle 노출", () => {
    const cell = cellWith((a) => ({ ...a, a: { ...a.a, status: "running", started_at: 0 } }));
    const { container } = render(<Topology cell={cell} activeIdx={0} cellTotal={1} elapsedSec={0} />);
    const node = container.querySelector('[data-testid="topology-node-a"]');
    expect(node?.querySelector(".halo-r1")).toBeTruthy();
    expect(node?.querySelector(".halo-r2")).toBeTruthy();
  });

  test("done agent 의 check-bg + check-mark 노출", () => {
    const cell = cellWith((a) => ({ ...a, a: { ...a.a, status: "done", duration_ms: 4200 } }));
    const { container } = render(<Topology cell={cell} activeIdx={0} cellTotal={1} elapsedSec={4.2} />);
    const node = container.querySelector('[data-testid="topology-node-a"]');
    expect(node?.querySelector(".check-bg")).toBeTruthy();
    expect(node?.querySelector(".check-mark")).toBeTruthy();
  });

  test("done agent role text 에 elapsed 표기", () => {
    const cell = cellWith((a) => ({ ...a, a: { ...a.a, status: "done", duration_ms: 4200 } }));
    const { container } = render(<Topology cell={cell} activeIdx={0} cellTotal={1} elapsedSec={4.2} />);
    const node = container.querySelector('[data-testid="topology-node-a"]');
    const roleText = node?.querySelector("text.role")?.textContent;
    expect(roleText).toContain("4.2s");
  });

  test("SVG defs 에 agent icon symbol 4개 (ic-a/b/j/v)", () => {
    const { container } = render(<Topology cell={makeCell()} activeIdx={0} cellTotal={1} elapsedSec={0} />);
    ["ic-a", "ic-b", "ic-j", "ic-v"].forEach((id) => {
      expect(container.querySelector(`#${id}`)).toBeTruthy();
    });
  });
});

describe("Topology — width stress", () => {
  test.each([320, 480, 720, 1080])("container %ipx 에서 viewBox 보존", (width) => {
    const { container } = render(
      <div style={{ width: `${width}px` }}>
        <Topology cell={makeCell()} activeIdx={0} cellTotal={1} elapsedSec={0} />
      </div>,
    );
    const svg = container.querySelector("svg.topo-svg")!;
    expect(svg.getAttribute("viewBox")).toBe("0 0 800 220");
    expect(svg.getAttribute("preserveAspectRatio")).toBe("xMidYMid meet");
    const a = container.querySelector('[data-testid="topology-node-a"]')!;
    expect(a.getAttribute("transform")).toBe("translate(140 70)");
    const j = container.querySelector('[data-testid="topology-node-judge"]')!;
    expect(j.getAttribute("transform")).toBe("translate(400 110)");
    const v = container.querySelector('[data-testid="topology-node-verifier"]')!;
    expect(v.getAttribute("transform")).toBe("translate(660 110)");
    const edgeAJ = container.querySelector('[data-testid="topology-edge-a-judge"]')!;
    expect(edgeAJ.getAttribute("d")).toBe("M 162 72 Q 280 88 376 106");
  });
});
