import { useEffect, useState } from "react";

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
  const earliestStart = cells[0]?.agents.a.started_at ?? null;
  const [elapsedSec, setElapsedSec] = useState(0);

  useEffect(() => {
    if (earliestStart === null) {
      setElapsedSec(0);
      return;
    }
    const tick = () => setElapsedSec((Date.now() - earliestStart) / 1000);
    tick();
    const t = setInterval(tick, 1000);
    return () => clearInterval(t);
  }, [earliestStart]);

  if (cells.length === 0) {
    if (isCatchUpPending) return null;
    return <DeluxeReconnectingPlaceholder />;
  }
  const activeCell =
    activeIndex !== null ? cells[activeIndex] ?? cells[cells.length - 1] : cells[cells.length - 1];
  if (!activeCell) return <DeluxeReconnectingPlaceholder />;
  const safeActiveIdx = activeIndex ?? cells.length - 1;
  return (
    <div
      data-testid="comparing-deluxe"
      className="deluxe-enter bg-white border border-slate-200 rounded-2xl overflow-hidden mt-4 shadow-[0_24px_56px_-20px_rgba(15,23,42,0.12)]"
    >
      <Topology
        cell={activeCell}
        activeIdx={safeActiveIdx}
        cellTotal={cells.length}
        elapsedSec={elapsedSec}
      />
      <CellPager cells={cells} activeIndex={activeIndex} activeCell={activeCell} />
      <div className="px-5 py-4">
        {AGENT_ORDER.map((id) => (
          <AgentBubble key={id} agentId={id} agent={activeCell.agents[id]} />
        ))}
      </div>
      <DeluxeFoot cells={cells} activeCell={activeCell} elapsedSec={elapsedSec} />
    </div>
  );
}

function DeluxeFoot({
  cells,
  activeCell,
  elapsedSec,
}: {
  cells: CellSlice[];
  activeCell: CellSlice;
  elapsedSec: number;
}) {
  const toolCallCount = cells.reduce(
    (n, c) =>
      n +
      Object.values(c.agents).reduce(
        (m, a) => m + a.subtasks.filter((s) => s.label.toLowerCase().includes("tool")).length,
        0,
      ),
    0,
  );
  const verifierStatus = activeCell.agents.verifier.status;
  const verifierState =
    verifierStatus === "pending"
      ? "verifier pending"
      : verifierStatus === "running"
        ? "verifier running"
        : verifierStatus === "done"
          ? "verifier done"
          : "verifier failed";
  return (
    <div data-testid="deluxe-foot" className="deluxe-foot">
      <div className="left">
        <span>4 agent harness</span>
        <span>
          elapsed <strong>{elapsedSec.toFixed(1)}s</strong>
        </span>
        <span>tool calls {toolCallCount}</span>
        <span>{verifierState}</span>
      </div>
      <div className="upstage">위탁 고지 · Upstage AI 송신 중</div>
    </div>
  );
}
