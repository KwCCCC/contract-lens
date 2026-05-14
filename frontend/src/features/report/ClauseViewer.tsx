import { useLayoutEffect, useRef } from "react";

import type { components } from "@/api/openapi";

import { AnchoredClause } from "./AnchoredClause";
import { centerOffset } from "./centerOffset";

type ClauseCard = components["schemas"]["ClauseCard"];

type Props = {
  clauses: ClauseCard[];
  activeClauseId: string | null;
  currentPage: number;
};

export function ClauseViewer({ clauses, activeClauseId, currentPage }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const visible = clauses.filter((c) => c.page === currentPage);

  useLayoutEffect(() => {
    const c = containerRef.current;
    if (!activeClauseId || !c) return;
    const target = c.querySelector<HTMLElement>(
      `.clause-anchor[data-clause="${activeClauseId}"]`,
    );
    if (!target) return;
    const offset = centerOffset(
      target.offsetTop,
      c.offsetTop,
      c.clientHeight,
      target.offsetHeight,
    );
    c.scrollTo({ top: offset, behavior: "smooth" });
  }, [activeClauseId, currentPage]);

  return (
    <div
      ref={containerRef}
      data-testid="clause-viewer"
      data-clause-viewer=""
      className="bg-white border border-ink-100 rounded-[14px] shadow-[0_1px_2px_rgba(15,23,42,0.03)] px-7 py-6 max-h-[640px] overflow-y-auto text-[13.5px] leading-[1.85] text-ink-900"
    >
      <div className="text-center text-[11px] text-ink-300 mb-[22px] tabular-nums">
        — {currentPage} —
      </div>
      {visible.map((c) => (
        <AnchoredClause key={c.id} clause={c} activeClauseId={activeClauseId} />
      ))}
    </div>
  );
}
