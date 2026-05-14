interface Props {
  itemsDone: number | null;
  itemsTotal: number | null;
}

const SOURCES = ["표준계약서", "판례", "업종 통계", "법령"];

export function RetrievalDetail({ itemsDone, itemsTotal }: Props) {
  const hasProgress = itemsTotal != null && itemsTotal > 0;
  const done = itemsDone ?? 0;
  const ratio = hasProgress ? Math.min(1, Math.max(0, done / itemsTotal)) : 0;

  return (
    <div data-testid="stage-detail-retrieving">
      <div className="flex items-baseline gap-1.5 mb-0.5">
        <span className="text-[12.5px] font-bold text-ink-700">
          각 조항에 맞는 근거 자료 검색
        </span>
        <span className="text-[9.5px] font-medium text-ink-400">RAG · Chroma + BM25</span>
      </div>
      <p className="text-[11px] text-ink-500 mt-0.5 mb-3">
        조항마다 표준조항·판례·업종 통계·법령을 검색해 모으는 중입니다.
      </p>

      <div className="flex items-center gap-2 text-[11.5px] mb-1.5">
        <span className="flex-1 text-ink-700">
          {hasProgress ? "근거 자료 검색 중" : "근거 자료를 찾는 중"}
        </span>
        {hasProgress && (
          <span className="text-cta-700 font-semibold num-mono tabular-nums">
            {done} <span className="text-ink-400 font-normal">/</span> {itemsTotal}
          </span>
        )}
      </div>

      <div
        className="relative h-1.5 rounded-full bg-ink-100 overflow-hidden mb-3.5"
        role="progressbar"
        aria-valuenow={hasProgress ? done : undefined}
        aria-valuemin={0}
        aria-valuemax={hasProgress ? itemsTotal : undefined}
      >
        <div
          className="absolute inset-y-0 left-0 rounded-full bg-cta-700 transition-[width] duration-500 ease-out"
          style={{ width: hasProgress ? `${ratio * 100}%` : "22%" }}
        />
        <div
          aria-hidden
          className="absolute inset-y-0 w-[38%] -skew-x-12 bg-white/45"
          style={{ animation: "al-sheen 1.6s ease-in-out infinite" }}
        />
      </div>

      <div className="flex gap-1.5 flex-wrap">
        {SOURCES.map((s) => (
          <span
            key={s}
            className="text-[10px] bg-paper border border-ink-200 text-ink-700 rounded-sm px-2 py-1"
          >
            {s}
          </span>
        ))}
      </div>
    </div>
  );
}
