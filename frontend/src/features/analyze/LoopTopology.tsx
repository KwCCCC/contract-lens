import type { AgentId, CellSlice } from "./agentState";
import { AGENT_LABEL } from "@/i18n/agent-labels";

const NODES: { id: AgentId; x: number; y: number; letter: string }[] = [
  { id: "a", x: 120, y: 48, letter: "기" },
  { id: "b", x: 120, y: 108, letter: "사" },
  { id: "judge", x: 400, y: 78, letter: "종" },
  { id: "verifier", x: 630, y: 78, letter: "점" },
];

const EDGES: { d: string; from: AgentId; to: AgentId }[] = [
  { d: "M 150 50 Q 320 64 372 74", from: "a", to: "judge" },
  { d: "M 150 106 Q 320 92 372 82", from: "b", to: "judge" },
  { d: "M 428 78 L 602 78", from: "judge", to: "verifier" },
];

function nodeClass(cell: CellSlice, id: AgentId): string {
  return `node ${cell.agents[id].status}`;
}

function edgeClass(cell: CellSlice, from: AgentId, to: AgentId): string {
  const f = cell.agents[from].status;
  const t = cell.agents[to].status;
  if (f === "done" && t === "done") return "edge done";
  if (f === "done" && t === "running") return "edge inflight";
  return "edge";
}

export function LoopTopology({ cell }: { cell: CellSlice }) {
  const improved = cell.rewrite_attempts > 0;
  return (
    <svg
      data-testid="loop-topology"
      viewBox="0 0 760 150"
      role="img"
      aria-label="에이전트 검토 흐름"
      className="topo-svg"
    >
      {EDGES.map((e) => (
        <path key={`${e.from}-${e.to}`} className={edgeClass(cell, e.from, e.to)} d={e.d} />
      ))}
      <path
        className={improved ? "edge improve" : "edge"}
        style={improved ? undefined : { opacity: 0.25 }}
        d="M 600 100 Q 600 138 460 138 Q 420 138 420 100"
      />
      {NODES.map((n) => (
        <g key={n.id} className={nodeClass(cell, n.id)} transform={`translate(${n.x} ${n.y})`}>
          <circle className="disc" r={22} />
          <text className="icon-letter" y={5} textAnchor="middle" fontSize={13} fontWeight={700}>
            {n.letter}
          </text>
          <text className="name" x={0} y={42} textAnchor="middle">
            {AGENT_LABEL[n.id].name}
          </text>
          <text className="role" x={0} y={56} textAnchor="middle">
            {AGENT_LABEL[n.id].role}
          </text>
        </g>
      ))}
    </svg>
  );
}
