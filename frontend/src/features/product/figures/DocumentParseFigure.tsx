function Dots() {
  return (
    <div className="flex gap-1">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

function PageThumb({
  recognized,
  scanning,
}: {
  recognized: boolean;
  scanning?: boolean;
}) {
  return (
    <div
      className={`flex-1 h-[42px] rounded-[3px] border relative ${
        recognized
          ? "border-risk-green/40 bg-riskBg-green"
          : "border-ink-100 bg-slate-50"
      }`}
    >
      <span className="absolute left-1 right-1 top-1.5 h-0.5 bg-ink-100 shadow-[0_4px_0_theme(colors.ink.100),0_8px_0_theme(colors.ink.100)]" />
      {recognized && (
        <span className="absolute left-1 right-1 top-[22px] h-1 rounded-sm bg-cta-700/20" />
      )}
      {scanning && (
        <span className="absolute left-1 right-1 top-3.5 h-px bg-cta-700/55" />
      )}
    </div>
  );
}

export function DocumentParseFigure() {
  return (
    <div
      data-testid="figure-document-parse"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_14px_32px_-20px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 px-2.5 py-1.5">
        <Dots />
      </div>
      <div className="p-3.5">
        <div className="text-[7.5px] font-bold text-ink-400 tracking-[0.06em] uppercase mb-2.5">
          문서 읽기 · Document Parse
        </div>
        <div className="flex gap-1.5 mb-2.5">
          <PageThumb recognized />
          <PageThumb recognized />
          <PageThumb recognized={false} scanning />
        </div>
        <div className="text-[7px] text-ink-500 leading-[1.7]">
          페이지 레이아웃 인식 <strong className="text-risk-green">3/3</strong>
          <br />표 구조 추출 <strong className="text-risk-green">2개</strong> ·
          조항 경계 분할{" "}
          <strong className="text-risk-green">12개</strong> 발견
        </div>
      </div>
    </div>
  );
}
