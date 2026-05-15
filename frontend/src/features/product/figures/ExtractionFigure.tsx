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
    <div className="border border-ink-200 rounded-[3px] px-1.5 py-1 bg-paper">
      <span className="block text-[5.5px] text-ink-400">{k}</span>
      <p className="mt-px text-[7px] text-ink-900 font-semibold leading-tight">{v}</p>
    </div>
  );
}

function MaskedKvCell({ k, mask }: { k: string; mask: string }) {
  return (
    <div className="border border-ink-200 rounded-[3px] px-1.5 py-1 bg-paper">
      <span className="block text-[5.5px] text-ink-400">{k}</span>
      <span className="mt-px inline-block text-[7px] font-semibold bg-riskBg-red text-risk-red rounded-sm px-1 tracking-[0.12em]">
        {mask}
      </span>
    </div>
  );
}

function PendingKvCell({ k, v }: { k: string; v: string }) {
  return (
    <div className="border border-dashed border-ink-200 rounded-[3px] px-1.5 py-1 bg-paper">
      <span className="block text-[5.5px] text-ink-400">{k}</span>
      <p className="mt-px text-[7px] text-ink-400 font-semibold leading-tight">{v}</p>
    </div>
  );
}

const PII_CHIPS = ["이름 2", "주소 1", "연락처 2"];

export function ExtractionFigure() {
  return (
    <div
      data-testid="figure-extraction"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_14px_32px_-20px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 px-2.5 py-1.5">
        <Dots />
      </div>
      <div className="p-3.5">
        <div className="flex items-baseline gap-1.5 mb-1">
          <span className="text-[8px] font-bold text-ink-700">계약 핵심 항목을 정형 데이터로</span>
          <span className="text-[6.5px] text-ink-400">Upstage Information Extract</span>
        </div>
        <p className="text-[6.5px] text-ink-500 mb-2">
          핵심 항목을 뽑고, 개인정보는 Upstage AI 에 보내기 전 가립니다.
        </p>

        <div className="grid grid-cols-3 gap-1 mb-2">
          <KvCell k="계약 종류" v="표준근로계약" />
          <KvCell k="근무 시작일" v="2024-03-01" />
          <KvCell k="월 급여" v="2,400,000원" />
          <MaskedKvCell k="사용자" mask="█████" />
          <MaskedKvCell k="근로자" mask="███" />
          <PendingKvCell k="근무 장소" v="추출 중…" />
        </div>

        <div className="bg-amber-50 border border-amber-100 rounded-md px-[7px] py-1.5">
          <div className="text-[7px] font-bold text-risk-amber mb-1">
            개인정보 5건을 가린 뒤 분석을 진행합니다
          </div>
          <div className="flex gap-[3px] flex-wrap">
            {PII_CHIPS.map((c) => (
              <span
                key={c}
                className="text-[6px] bg-white border border-amber-100 text-risk-amber rounded-sm px-1.5 py-px"
              >
                {c}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
