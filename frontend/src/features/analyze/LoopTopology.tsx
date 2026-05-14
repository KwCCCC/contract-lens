import type { AgentId, CellSlice, LoopRole } from "./agentState";
import { AGENT_LABEL, LOOP_ROLE_LABEL } from "@/i18n/agent-labels";

const NODES: { id: AgentId; x: number; y: number; letter: string; r: number }[] = [
  { id: "a", x: 120, y: 48, letter: "기", r: 22 },
  { id: "b", x: 120, y: 108, letter: "사", r: 22 },
  { id: "judge", x: 440, y: 88, letter: "종", r: 24 },
  { id: "verifier", x: 630, y: 88, letter: "점", r: 22 },
];

const EDGES: { d: string; from: AgentId; to: AgentId }[] = [
  { d: "M 150 48 Q 320 64 410 84", from: "a", to: "judge" },
  { d: "M 150 108 Q 320 96 410 92", from: "b", to: "judge" },
  { d: "M 470 88 L 600 88", from: "judge", to: "verifier" },
];

const ROLE_LABELS: { role: LoopRole; x: number; y: number; fill: string; suffix: string }[] = [
  { role: "act", x: 135, y: 138, fill: "#0369A1", suffix: "" },
  { role: "judge", x: 440, y: 20, fill: "#0F172A", suffix: "" },
  { role: "verify", x: 630, y: 20, fill: "#A16207", suffix: "" },
  { role: "improve", x: 515, y: 138, fill: "#D97706", suffix: " ↺" },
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
        d="M 600 110 Q 600 142 460 142 Q 430 142 430 112"
      />
      {NODES.map((n) => (
        <g key={n.id} className={nodeClass(cell, n.id)} transform={`translate(${n.x} ${n.y})`}>
          <circle className="disc" r={n.r} />
          <text className="icon-letter" y={5} textAnchor="middle" fontSize={13} fontWeight={700}>
            {n.letter}
          </text>
          <text className="name" x={0} y={n.r + 20} textAnchor="middle">
            {AGENT_LABEL[n.id].name}
          </text>
          <text className="role" x={0} y={n.r + 34} textAnchor="middle">
            {AGENT_LABEL[n.id].role}
          </text>
        </g>
      ))}
      {ROLE_LABELS.map((l) => (
        <text
          key={l.role}
          x={l.x}
          y={l.y}
          textAnchor="middle"
          fontSize={10}
          fontWeight={700}
          fill={l.fill}
        >
          {LOOP_ROLE_LABEL[l.role]}
          {l.suffix}
        </text>
      ))}
    </svg>
  );
}
