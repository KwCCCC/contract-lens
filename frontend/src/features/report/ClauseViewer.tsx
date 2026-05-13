import { useLayoutEffect, useRef } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";

import type { components } from "@/api/openapi";

import { AnchoredClause } from "./AnchoredClause";

type ClauseCard = components["schemas"]["ClauseCard"];

type Props = {
  clauses: ClauseCard[];
  activeClauseId: string | null;
  currentPage: number;
};

export function pageRange(clauses: ClauseCard[], currentPage: number) {
  const pages = Array.from(new Set(clauses.map((c) => c.page))).sort(
    (a, b) => a - b,
  );
  const idx = pages.indexOf(currentPage);
  return {
    prev: idx > 0 ? (pages[idx - 1] ?? null) : null,
    next: idx >= 0 && idx < pages.length - 1 ? (pages[idx + 1] ?? null) : null,
  };
}

export function PageNav({
  currentPage,
  prevPage,
  nextPage,
  totalPageCount,
  onChange,
}: {
  currentPage: number;
  prevPage: number | null;
  nextPage: number | null;
  totalPageCount: number;
  onChange: (p: number) => void;
}) {
  return (
    <div className="inline-flex items-center gap-2" data-testid="page-nav">
      <button
        type="button"
        data-testid="page-prev"
        disabled={prevPage === null}
        onClick={() => prevPage !== null && onChange(prevPage)}
        className="w-7 h-7 rounded-full border border-ink-100 bg-white text-ink-500 inline-flex items-center justify-center hover:text-ink-900 hover:border-ink-200 disabled:opacity-40 transition-all duration-150"
        aria-label="이전 페이지"
      >
        <ChevronLeft className="w-3.5 h-3.5" />
      </button>
      <span
        data-testid="page-indicator"
        className="text-xs text-ink-500 tabular-nums min-w-[40px] text-center"
      >
        {currentPage} / {totalPageCount}
      </span>
      <button
        type="button"
        data-testid="page-next"
        disabled={nextPage === null}
        onClick={() => nextPage !== null && onChange(nextPage)}
        className="w-7 h-7 rounded-full border border-ink-100 bg-white text-ink-500 inline-flex items-center justify-center hover:text-ink-900 hover:border-ink-200 disabled:opacity-40 transition-all duration-150"
        aria-label="다음 페이지"
      >
        <ChevronRight className="w-3.5 h-3.5" />
      </button>
    </div>
  );
}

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
    const offset = target.offsetTop - c.offsetTop - 20;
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
