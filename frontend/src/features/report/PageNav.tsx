import { ChevronLeft, ChevronRight } from "lucide-react";

type Props = {
  currentPage: number;
  prevPage: number | null;
  nextPage: number | null;
  totalPageCount: number;
  onChange: (p: number) => void;
};

export function PageNav({
  currentPage,
  prevPage,
  nextPage,
  totalPageCount,
  onChange,
}: Props) {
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
