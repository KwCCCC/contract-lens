import { useLayoutEffect, useMemo, useRef } from "react";

import type { components } from "@/api/openapi";

import { AnchoredClause } from "./AnchoredClause";

type ClauseCard = components["schemas"]["ClauseCard"];

type Props = {
  clauses: ClauseCard[];
  activeClauseId: string | null;
  currentPage: number;
  onPageChange: (p: number) => void;
  totalPageCount: number;
};

function PageNavBar({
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
    <div className="flex items-center justify-between mb-3" data-testid="page-nav">
      <h2 className="text-sm font-semibold text-slate-700 uppercase tracking-wider">
        계약서 원본
      </h2>
      <div className="flex items-center gap-2 text-xs text-slate-500">
        <button
          type="button"
          data-testid="page-prev"
          disabled={prevPage === null}
          onClick={() => prevPage !== null && onChange(prevPage)}
          className="hover:text-slate-900 px-2 py-1 rounded hover:bg-slate-100 disabled:opacity-40"
          aria-label="이전 페이지"
        >
          ←
        </button>
        <span className="tabular-nums" data-testid="page-indicator">
          {currentPage} / {totalPageCount}
        </span>
        <button
          type="button"
          data-testid="page-next"
          disabled={nextPage === null}
          onClick={() => nextPage !== null && onChange(nextPage)}
          className="hover:text-slate-900 px-2 py-1 rounded hover:bg-slate-100 disabled:opacity-40"
          aria-label="다음 페이지"
        >
          →
        </button>
      </div>
    </div>
  );
}

export function ClauseViewer({
  clauses,
  activeClauseId,
  currentPage,
  onPageChange,
  totalPageCount,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const visible = clauses.filter((c) => c.page === currentPage);
  const pages = useMemo(
    () => Array.from(new Set(clauses.map((c) => c.page))).sort((a, b) => a - b),
    [clauses],
  );
  const currentIdx = pages.indexOf(currentPage);
  const prevPage = currentIdx > 0 ? (pages[currentIdx - 1] ?? null) : null;
  const nextPage =
    currentIdx >= 0 && currentIdx < pages.length - 1
      ? (pages[currentIdx + 1] ?? null)
      : null;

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
    <div>
      <PageNavBar
        currentPage={currentPage}
        prevPage={prevPage}
        nextPage={nextPage}
        totalPageCount={totalPageCount}
        onChange={onPageChange}
      />
      <div
        ref={containerRef}
        data-testid="clause-viewer"
        data-clause-viewer=""
        className="bg-white border border-slate-200 rounded-lg shadow-card px-6 py-5 max-h-[640px] overflow-y-auto text-[13px] leading-7 text-slate-900"
      >
        <div className="text-center text-xs text-slate-500 mb-4 tabular-nums">
          — {currentPage} —
        </div>
        {visible.map((c) => (
          <AnchoredClause key={c.id} clause={c} activeClauseId={activeClauseId} />
        ))}
      </div>
    </div>
  );
}
