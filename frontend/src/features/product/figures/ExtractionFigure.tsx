function Dots() {
  return (
    <div className="flex gap-1">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

function KvCell({ k, v }: { k: string; v: string }) {
  return (
    <div className="border border-slate-100 rounded-[3px] px-1.5 py-1">
      <span className="block text-[5.5px] text-ink-400 font-bold uppercase tracking-[0.04em]">
        {k}
      </span>
      <p className="mt-px text-[7px] text-ink-700 font-semibold">{v}</p>
    </div>
  );
}

export function ExtractionFigure() {
  const piiKinds = ["이름", "주소", "연락처", "주민번호"];
  return (
    <div
      data-testid="figure-extraction"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_14px_32px_-20px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 px-2.5 py-1.5">
        <Dots />
      </div>
      <div className="p-3.5">
        <div className="text-[7.5px] font-bold text-ink-400 tracking-[0.06em] uppercase mb-2.5">
          항목 추출 · Information Extract
        </div>
        <div className="grid grid-cols-2 gap-1 mb-2">
          <KvCell k="임대인" v="홍○○" />
          <KvCell k="임차인" v="김○○" />
          <KvCell k="보증금" v="3,000만원" />
          <KvCell k="월 차임" v="180만원" />
        </div>
        <div className="bg-cta-300/10 border border-cta-300/35 rounded-md px-[7px] py-1.5">
          <div className="text-[7px] font-bold text-cta-500 mb-1">
            개인정보를 가린 뒤 분석합니다
          </div>
          <div className="flex gap-[3px] flex-wrap">
            {piiKinds.map((k) => (
              <span
                key={k}
                className="text-[6px] bg-white border border-cta-300/40 text-cta-500 rounded-full px-1.5 py-px"
              >
                {k}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
