import { useEffect, useRef } from "react";

import type { CellSlice } from "./agentState";

interface Props {
  cells: CellSlice[];
  activeIndex: number | null;
  activeCell: CellSlice | null;
}

export function CellPager({ cells, activeIndex, activeCell }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (activeIndex === null) return;
    const el = containerRef.current?.querySelector<HTMLDivElement>(
      `[data-testid="cell-chip-${activeIndex}"]`,
    );
    el?.scrollIntoView({ inline: "center", behavior: "smooth", block: "nearest" });
  }, [activeIndex]);

  return (
    <div data-testid="cell-bar" className="cell-bar">
      {activeCell && (
        <div className="cb-title">
          {activeCell.title}
          <small>{activeCell.clause_ref}</small>
        </div>
      )}
      <div ref={containerRef} data-testid="cell-pager" className="cell-chips">
        {cells.map((c, i) => {
          const status = i === activeIndex ? "active" : c.status === "done" ? "done" : "pending";
          return (
            <div
              key={c.cell_id}
              data-testid={`cell-chip-${i}`}
              data-status={status}
              className={`cell-chip ${status}`}
            >
              <span className="marker" />
              {i + 1}
            </div>
          );
        })}
      </div>
    </div>
  );
}
