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
    { id: "a-judge",        from: "a",     to: "judge",    d: "M 162 72 Q 280 88 376 106" },
    { id: "b-judge",        from: "b",     to: "judge",    d: "M 162 148 Q 280 132 376 114" },
    { id: "judge-verifier", from: "judge", to: "verifier", d: "M 424 110 L 636 110" },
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
  if (from === "done" && to === "done") return "done";
  if (from === "done" && to === "running") return "inflight";
  return "pending";
}

function formatRole(id: AgentId, cell: CellSlice): string {
  const agent = cell.agents[id];
  const baseRoleByStatus = {
    a:        { pending: "법무 · 표준",        running: "분석 중...", done: "법무",      failed: "법무" },
    b:        { pending: "실무 · 통계+판례",   running: "분석 중...", done: "실무",      failed: "실무" },
    judge:    { pending: "종합 판단",          running: "판단 중...", done: "종합",      failed: "종합" },
    verifier: { pending: "법적 해석 검사",     running: "검사 중",    done: "검사",      failed: "검사 실패" },
  } as const;
  const base = baseRoleByStatus[id][agent.status];
  if (agent.status === "done" && agent.duration_ms !== undefined) {
    return `${base} · ${(agent.duration_ms / 1000).toFixed(1)}s`;
  }
  return base;
}

interface Props {
  cell: CellSlice;
  activeIdx: number;
  cellTotal: number;
  elapsedSec: number;
}

export function Topology({ cell, activeIdx, cellTotal, elapsedSec }: Props) {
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
    <div className="topology">
      <div className="topology-head">
        <span className="eyebrow">Multi-agent topology · cell {activeIdx + 1} of {cellTotal}</span>
        <div className="topology-meta">
          elapsed <strong>{elapsedSec.toFixed(1)}s</strong> · 4 agent
        </div>
      </div>
      <svg
        data-testid="topology-svg"
        viewBox="0 0 800 220"
        preserveAspectRatio="xMidYMid meet"
        role="img"
        aria-label="agent topology"
        className={`topo-svg ${resetting ? "cell-resetting" : ""}`}
      >
        <defs>
          <symbol id="ic-a" viewBox="0 0 24 24">
            <path d="M12 3v18M3 8h18M5 12l3 6 3-6M13 12l3 6 3-6" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
          </symbol>
          <symbol id="ic-b" viewBox="0 0 24 24">
            <path d="M4 20V8M10 20V4M16 20v-9M22 20H2" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
          </symbol>
          <symbol id="ic-j" viewBox="0 0 24 24">
            <path d="M12 3v9M5 7l14 5M5 12l14 5M9 21h6M12 12v9" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
          </symbol>
          <symbol id="ic-v" viewBox="0 0 24 24">
            <path d="M12 3l8 4v5c0 5-3.5 8-8 9-4.5-1-8-4-8-9V7l8-4z" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinejoin="round" />
            <path d="M8.5 12l2.5 2.5 4.5-5" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
          </symbol>
          <marker id="arr-emerald" markerWidth="10" markerHeight="10" refX="6" refY="5" orient="auto">
            <path d="M0,0 L8,5 L0,10 z" fill="#047857" />
          </marker>
          <marker id="arr-blue" markerWidth="10" markerHeight="10" refX="6" refY="5" orient="auto">
            <path d="M0,0 L8,5 L0,10 z" fill="#0369A1" />
          </marker>
        </defs>

        {TOPOLOGY.edges.map((e) => {
          const state = edgeState(cell, e);
          return (
            <path
              key={e.id}
              data-testid={`topology-edge-${e.id}`}
              data-state={state}
              className={`edge ${state}`}
              d={e.d}
              markerEnd={state === "inflight" ? "url(#arr-blue)" : "url(#arr-emerald)"}
            >
              {state === "inflight" && (
                <animate attributeName="stroke-dashoffset" from="0" to="-20" dur="0.8s" repeatCount="indefinite" />
              )}
            </path>
          );
        })}

        {(Object.keys(TOPOLOGY.nodes) as AgentId[]).map((id) => {
          const node = TOPOLOGY.nodes[id];
          const state = nodeState(cell, id);
          return (
            <g
              key={id}
              data-testid={`topology-node-${id}`}
              data-state={state}
              className={`node ${id} ${state}`}
              transform={`translate(${node.x} ${node.y})`}
            >
              {state === "running" && <circle className="halo-r2" r={36} />}
              {state === "running" && <circle className="halo-r1" r={48} />}
              <circle className="disc" r={22} />
              <svg x={-10} y={-10} width={20} height={20} overflow="visible" className="icon-letter">
                <use href={`#ic-${node.letter.toLowerCase()}`} />
              </svg>
              {state === "done" && (
                <>
                  <circle className="check-bg" cx={17} cy={-17} r={7} fill="#fff" stroke="#059669" strokeWidth={1.5} />
                  <path className="check-mark" d="M 14 -17 l 2.2 2.2 l 4 -4" stroke="#059669" strokeWidth={2} fill="none" strokeLinecap="round" strokeLinejoin="round" />
                </>
              )}
              <text className="name" x={0} y={44} textAnchor="middle">{node.label}</text>
              <text className="role" x={0} y={58} textAnchor="middle">{formatRole(id, cell)}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
