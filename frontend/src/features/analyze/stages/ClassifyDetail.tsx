interface ClauseRow {
  clause: string;
  topic: string;
  state: "done" | "running" | "pending";
}

const ROWS: ClauseRow[] = [
  { clause: "제5조", topic: "근로시간·휴게", state: "done" },
  { clause: "제6조", topic: "임금", state: "done" },
  { clause: "제8조", topic: "위약금 예정", state: "done" },
  { clause: "제9조", topic: "수습기간 · 분류 중...", state: "running" },
  { clause: "제10조", topic: "대기", state: "pending" },
];

const TAG_BY_STATE: Record<ClauseRow["state"], string> = {
  done: "bg-muted text-ink-700 border border-transparent",
  running: "bg-cta-700/10 text-cta-700 border border-cta-700/20 al-breathe",
  pending: "bg-paper text-ink-400 border border-dashed border-ink-200",
};

const DOT_BY_STATE: Record<ClauseRow["state"], string> = {
  done: "bg-ink-300",
  running: "bg-cta-700",
  pending: "bg-ink-200",
};

export function ClassifyDetail() {
  return (
    <div data-testid="stage-detail-classifying">
      <div className="flex items-baseline gap-1.5 mb-0.5">
        <span className="text-[12.5px] font-bold text-ink-700">
          각 조항을 근로기준법 쟁점별로 분류
        </span>
        <span className="text-[9.5px] font-medium text-ink-400">Solar Pro 3</span>
      </div>
      <p className="text-[11px] text-ink-500 mt-0.5 mb-3">
        조항마다 어떤 법적 쟁점에 해당하는지 매칭해 검토 대상을 정합니다.
      </p>

      <div className="flex flex-col gap-1.5">
        {ROWS.map((r) => (
          <div
            key={r.clause}
            data-testid="clause-tag-row"
            className="flex items-center gap-2 text-[11.5px]"
          >
            <span
              aria-hidden
              className={[
                "w-1.5 h-1.5 rounded-full shrink-0",
                DOT_BY_STATE[r.state],
              ].join(" ")}
            />
            <span className="w-11 text-ink-500 shrink-0 tabular-nums">{r.clause}</span>
            <span
              className={[
                "text-[10px] rounded-[5px] px-2 py-0.5 leading-tight transition-colors",
                TAG_BY_STATE[r.state],
              ].join(" ")}
            >
              {r.topic}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
