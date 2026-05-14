import { AgentBubble } from "./AgentBubble";
import { CellPager } from "./CellPager";
import { DeluxeReconnectingPlaceholder } from "./DeluxeReconnectingPlaceholder";
import { Topology } from "./Topology";
import type { AgentId, CellSlice } from "./agentState";

interface Props {
  cells: CellSlice[];
  activeIndex: number | null;
  isCatchUpPending: boolean;
}

const AGENT_ORDER: AgentId[] = ["a", "b", "judge", "verifier"];

export function ComparingDeluxe({ cells, activeIndex, isCatchUpPending }: Props) {
  if (cells.length === 0) {
    if (isCatchUpPending) return null;
    return <DeluxeReconnectingPlaceholder />;
  }
  const activeCell = activeIndex !== null ? cells[activeIndex] ?? cells[cells.length - 1] : cells[cells.length - 1];
  if (!activeCell) return <DeluxeReconnectingPlaceholder />;
  return (
    <div data-testid="comparing-deluxe" className="deluxe-enter bg-white border border-slate-200 rounded-xl p-5 mt-4">
      <Topology cell={activeCell} />
      <div className="mt-3 mb-3">
        <CellPager cells={cells} activeIndex={activeIndex} />
      </div>
      <div className="mt-3">
        {AGENT_ORDER.map((id) => (
          <AgentBubble key={id} agentId={id} agent={activeCell.agents[id]} />
        ))}
      </div>
      <DeluxeFoot activeCell={activeCell} />
    </div>
  );
}

function DeluxeFoot({ activeCell }: { activeCell: CellSlice }) {
  const startedAt = activeCell.agents.a.started_at ?? activeCell.agents.b.started_at ?? null;
  const elapsedMs = startedAt !== null ? Date.now() - startedAt : null;
  return (
    <div
      data-testid="deluxe-foot"
      className="mt-3 pt-3 border-t border-slate-100 flex items-center gap-3 text-[11px] text-slate-500"
    >
      <span>4 agent harness</span>
      {elapsedMs !== null && (
        <span>
          elapsed{" "}
          <strong className="text-slate-900 font-semibold tabular-nums">
            {(elapsedMs / 1000).toFixed(1)}s
          </strong>
        </span>
      )}
      <span className="ml-auto">위탁 고지: Upstage AI 송신 중</span>
    </div>
  );
}
