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

function MaskedKvCell({ k, mask }: { k: string; mask: string }) {
  return (
    <div className="border border-slate-100 rounded-[3px] px-1.5 py-1">
      <span className="block text-[5.5px] text-ink-400 font-bold uppercase tracking-[0.04em]">
        {k}
      </span>
      <span className="mt-px inline-block text-[7px] font-semibold bg-riskBg-red text-risk-red rounded-sm px-1 tracking-[0.12em]">
        {mask}
      </span>
    </div>
  );
}

export function ExtractionFigure() {
  const piiKinds = ["이름 2", "주소 1", "연락처 2"];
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
          <MaskedKvCell k="임대인" mask="█████" />
          <MaskedKvCell k="임차인" mask="███" />
          <KvCell k="보증금" v="3,000만원" />
          <KvCell k="월 차임" v="180만원" />
        </div>
        <div className="bg-amber-50 border border-amber-100 rounded-md px-[7px] py-1.5">
          <div className="text-[7px] font-bold text-risk-amber mb-1">
            개인정보 5건을 가린 뒤 분석을 진행합니다
          </div>
          <div className="flex gap-[3px] flex-wrap">
            {piiKinds.map((k) => (
              <span
                key={k}
                className="text-[6px] bg-riskBg-amber border border-amber-100 text-risk-amber rounded-full px-1.5 py-px"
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
