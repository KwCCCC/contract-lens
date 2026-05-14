import { AGENT_LABEL } from "@/i18n/agent-labels";
import { cn } from "@/lib/utils";

import type { AgentId, AgentSlice, CellSlice } from "./agentState";
import { AGENT_ORDER, agentDisplayText } from "./comparingView";

function TraceDot({ status }: { status: AgentSlice["status"] }) {
  return (
    <span
      className={cn(
        "relative inline-flex items-center justify-center rounded-full shrink-0 mt-0.5",
        "w-[15px] h-[15px]",
        status === "done" && "bg-riskBg-green",
        status === "running" && "bg-cta-700 al-pulse-ring",
        status === "pending" && "bg-muted",
        status === "failed" && "bg-red-50",
      )}
    >
      {status === "done" && (
        <svg viewBox="0 0 12 12" className="w-[9px] h-[9px]" aria-hidden="true">
          <path
            d="M2.5 6.3 L5 8.8 L9.5 3.5"
            stroke="hsl(var(--risk-green))"
            strokeWidth="1.8"
            fill="none"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      )}
      {status === "running" && <span className="w-[6px] h-[6px] rounded-full bg-white" />}
      {status === "pending" && <span className="w-[4px] h-[4px] rounded-full bg-ink-400" />}
      {status === "failed" && (
        <svg viewBox="0 0 12 12" className="w-[8px] h-[8px]" aria-hidden="true">
          <path
            d="M3.5 3.5 L8.5 8.5 M8.5 3.5 L3.5 8.5"
            stroke="hsl(var(--risk-red))"
            strokeWidth="1.8"
            fill="none"
            strokeLinecap="round"
          />
        </svg>
      )}
    </span>
  );
}

function AgentRow({ cell, id, index }: { cell: CellSlice; id: AgentId; index: number }) {
  const slice = cell.agents[id];
  const label = AGENT_LABEL[id];
  const text = agentDisplayText(slice);
  const running = slice.status === "running";
  const pending = slice.status === "pending";
  return (
    <div
      data-testid="agent-row"
      className="flex gap-2 py-[3px] items-start al-rise"
      style={{ animationDelay: `${index * 60}ms` }}
    >
      <TraceDot status={slice.status} />
      <div className="min-w-0 flex-1">
        <span
          className={cn(
            "text-[11px] font-semibold",
            pending ? "text-ink-400" : "text-ink-900",
          )}
        >
          {label.name}
        </span>
        {slice.duration_ms != null && (
          <span className="text-[9px] text-ink-400 ml-1.5 num-mono">
            +{(slice.duration_ms / 1000).toFixed(1)}s
          </span>
        )}
        {text && (
          <div
            className={cn(
              "text-[11px] leading-snug mt-0.5",
              running ? "al-shimmer" : "text-ink-700",
            )}
          >
            {text}
          </div>
        )}
      </div>
    </div>
  );
}

export function ClauseTrace({ cell }: { cell: CellSlice }) {
  return (
    <div
      data-testid={`clause-trace-${cell.cell_id}`}
      className="border border-ink-200 rounded-lg px-3 py-2.5 bg-white"
    >
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <span className="text-[12px] font-bold text-ink-900 min-w-0 truncate">
          {cell.title}
        </span>
        <span className="shrink-0 text-[9px] text-cta-700 bg-cta-700/10 rounded-sm px-1.5 py-0.5 font-semibold">
          검토 중
        </span>
      </div>
      {AGENT_ORDER.map((id, i) => (
        <AgentRow key={id} cell={cell} id={id} index={i} />
      ))}
    </div>
  );
}
