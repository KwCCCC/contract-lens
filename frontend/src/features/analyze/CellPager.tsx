import { useEffect, useRef } from "react";

import type { CellSlice } from "./agentState";

interface Props {
  cells: CellSlice[];
  activeIndex: number | null;
}

export function CellPager({ cells, activeIndex }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (activeIndex === null) return;
    const el = containerRef.current?.querySelector<HTMLDivElement>(
      `[data-testid="cell-chip-${activeIndex}"]`,
    );
    el?.scrollIntoView({ inline: "center", behavior: "smooth", block: "nearest" });
  }, [activeIndex]);

  return (
    <div
      ref={containerRef}
      data-testid="cell-pager"
      className="overflow-x-auto py-1.5 -mx-1 px-1"
      style={{ scrollbarWidth: "thin", scrollbarColor: "#cbd5e1 transparent" }}
    >
      <div className="flex gap-1.5 w-max">
        {cells.map((c, i) => {
          const status = i === activeIndex ? "active" : c.status === "done" ? "done" : "pending";
          return (
            <div
              key={c.cell_id}
              data-testid={`cell-chip-${i}`}
              data-status={status}
              className={
                "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs border tabular-nums flex-none " +
                (status === "active"
                  ? "bg-blue-50 border-slate-700 text-slate-900 font-semibold"
                  : status === "done"
                  ? "bg-white border-slate-200 text-slate-500"
                  : "bg-white border-slate-200 text-slate-400")
              }
            >
              <span
                className={
                  "w-1.5 h-1.5 rounded-full " +
                  (status === "active"
                    ? "bg-blue-500"
                    : status === "done"
                    ? "bg-emerald-700"
                    : "bg-slate-300")
                }
              />
              {i + 1}
            </div>
          );
        })}
      </div>
    </div>
  );
}
