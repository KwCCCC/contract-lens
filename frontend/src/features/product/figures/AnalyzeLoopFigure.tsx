function Dots() {
  return (
    <div className="flex gap-1.5 items-center">
      <span className="w-[7px] h-[7px] rounded-full bg-[#f87171]" />
      <span className="w-[7px] h-[7px] rounded-full bg-[#fbbf24]" />
      <span className="w-[7px] h-[7px] rounded-full bg-[#34d399]" />
    </div>
  );
}

function RailNode({
  state,
  label,
  glyph,
}: {
  state: "done" | "active" | "wait";
  label: string;
  glyph: string;
}) {
  const tone =
    state === "done"
      ? "bg-riskBg-green text-risk-green"
      : state === "active"
        ? "bg-ink-900 text-white"
        : "bg-slate-100 text-ink-300";
  return (
    <div className="flex-1 text-center">
      <div
        className={`w-[26px] h-[26px] rounded-lg mx-auto mb-1.5 flex items-center justify-center text-[11px] ${tone}`}
      >
        {glyph}
      </div>
      <span className="text-[7.5px] text-ink-400 font-semibold">{label}</span>
    </div>
  );
}

export function AnalyzeLoopFigure() {
  return (
    <div
      data-testid="figure-analyze-loop"
      className="bg-white border border-ink-100 rounded-xl overflow-hidden shadow-[0_24px_50px_-22px_rgba(15,23,42,0.4)]"
    >
      <div className="bg-slate-100 px-3 py-1.5">
        <Dots />
      </div>
      <div className="p-[18px]">
        <div className="text-[8px] tracking-[0.12em] text-ink-400 font-bold">
          AGENTIC LOOP
        </div>
        <div className="text-[13px] font-extrabold tracking-[-0.02em] mt-1.5 mb-3.5">
          4개 에이전트가 조항을 함께 검토합니다
        </div>
        <div className="flex items-center mb-3.5">
          <RailNode state="done" label="문서 읽기" glyph="✓" />
          <span className="w-3 h-px bg-ink-100 mb-4" />
          <RailNode state="done" label="항목 추출" glyph="✓" />
          <span className="w-3 h-px bg-ink-100 mb-4" />
          <RailNode state="active" label="표준 대조" glyph="◆" />
          <span className="w-3 h-px bg-ink-100 mb-4" />
          <RailNode state="wait" label="리포트" glyph="○" />
        </div>
        <div className="border-[1.5px] border-ink-100 rounded-lg p-3.5 bg-slate-50">
          <span className="inline-block text-[7.5px] font-bold text-cta-500 bg-cta-500/10 rounded px-1.5 py-0.5 mb-2">
            Solar Pro 3 · RAG
          </span>
          <div className="bg-white border border-ink-100 rounded-md px-2.5 py-2 mb-1.5">
            <div className="text-[7.5px] font-bold text-cta-500 mb-1">
              행동 · 기준 검토 에이전트
            </div>
            <div className="h-[5px] rounded-[3px] bg-ink-100 mb-[3px] w-[80%]" />
            <div className="h-[5px] rounded-[3px] bg-ink-100 w-[55%]" />
          </div>
          <div className="bg-white border border-ink-100 rounded-md px-2.5 py-2">
            <div className="text-[7.5px] font-bold text-risk-amber mb-1">
              검증 · 분석 내용 검증 에이전트
            </div>
            <div className="h-[5px] rounded-[3px] bg-ink-100 w-[72%]" />
          </div>
        </div>
      </div>
    </div>
  );
}
