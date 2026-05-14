import { useEffect, useRef, useState } from "react";

import type { AgentId, CellSlice } from "./agentState";

type EdgeId = `${AgentId}-${AgentId}`;

interface NodeDef {
  x: number;
  y: number;
  label: string;
  letter: string;
}

interface EdgeDef {
  id: EdgeId;
  from: AgentId;
  to: AgentId;
  d: string;
}

export const TOPOLOGY: { nodes: Record<AgentId, NodeDef>; edges: EdgeDef[] } = {
  nodes: {
    a:        { x: 140, y: 70,  label: "Analyzer A", letter: "A" },
    b:        { x: 140, y: 150, label: "Analyzer B", letter: "B" },
    judge:    { x: 400, y: 110, label: "Judge",      letter: "J" },
    verifier: { x: 660, y: 110, label: "Verifier",   letter: "V" },
  },
  edges: [
    { id: "a-judge",     from: "a",     to: "judge",    d: "M 175 70 Q 280 70 380 105" },
    { id: "b-judge",     from: "b",     to: "judge",    d: "M 175 150 Q 280 150 380 115" },
    { id: "judge-verifier", from: "judge", to: "verifier", d: "M 425 110 L 635 110" },
  ],
};

type NodeState = "pending" | "running" | "done" | "failed";
type EdgeState = "pending" | "inflight" | "done";

function nodeState(slice: CellSlice, id: AgentId): NodeState {
  return slice.agents[id].status;
}

function edgeState(slice: CellSlice, edge: EdgeDef): EdgeState {
  const from = nodeState(slice, edge.from);
  const to = nodeState(slice, edge.to);
  if (from === "done" && to !== "pending") return to === "done" ? "done" : "inflight";
  if (from === "done" && to === "done") return "done";
  if (from === "done" && to === "pending") return "pending";
  return "pending";
}

export function Topology({ cell }: { cell: CellSlice }) {
  const prevIdRef = useRef<string | null>(null);
  const [resetting, setResetting] = useState(false);

  useEffect(() => {
    if (prevIdRef.current !== null && prevIdRef.current !== cell.cell_id) {
      setResetting(true);
      const t = setTimeout(() => setResetting(false), 280);
      prevIdRef.current = cell.cell_id;
      return () => clearTimeout(t);
    }
    prevIdRef.current = cell.cell_id;
  }, [cell.cell_id]);

  return (
    <svg
      data-testid="topology-svg"
      viewBox="0 0 800 220"
      preserveAspectRatio="xMidYMid meet"
      className={`topology-svg w-full h-auto ${resetting ? "cell-resetting" : ""}`}
    >
      {TOPOLOGY.edges.map((e) => (
        <path
          key={e.id}
          data-testid={`topology-edge-${e.id}`}
          data-state={edgeState(cell, e)}
          className="topology-edge"
          d={e.d}
        />
      ))}
      {(Object.keys(TOPOLOGY.nodes) as AgentId[]).map((id) => {
        const node = TOPOLOGY.nodes[id];
        const state = nodeState(cell, id);
        return (
          <g
            key={id}
            data-testid={`topology-node-${id}`}
            data-state={state}
            className={`topology-node ${id} ${state}`}
            transform={`translate(${node.x} ${node.y})`}
          >
            <circle className="halo" r="28" />
            <circle className="disc" r={id === "judge" ? 22 : 20} />
            <text className="icon-letter" textAnchor="middle" dominantBaseline="central">
              {node.letter}
            </text>
            <g className="check-badge" transform="translate(15 -15)">
              <circle r="8" fill="#fff" stroke="#059669" strokeWidth="1.5" />
              <path
                d="M -3 0 L -1 2 L 3 -2"
                stroke="#059669"
                strokeWidth="2"
                fill="none"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </g>
            <text className="label" y="40" textAnchor="middle">
              {node.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
