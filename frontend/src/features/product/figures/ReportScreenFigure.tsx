function Dots() {
  return (
    <div className="flex gap-1 items-center">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

function MiniStat({
  value,
  label,
  tone,
}: {
  value: string;
  label: string;
  tone: "muted" | "green" | "neutral";
}) {
  const valueTone =
    tone === "muted"
      ? "text-ink-300"
      : tone === "green"
        ? "text-risk-green"
        : "text-ink-900";
  const labelTone = tone === "muted" ? "text-ink-300" : "text-ink-500";
  return (
    <div className="text-right">
      <div className={`text-[11px] font-bold leading-none ${valueTone}`}>
        {value}
      </div>
      <div className={`text-[6.5px] mt-0.5 ${labelTone}`}>{label}</div>
    </div>
  );
}

function RiskCardRow({
  level,
  badge,
  title,
  summary,
}: {
  level: "red" | "amber";
  badge: string;
  title: string;
  summary: string;
}) {
  const badgeTone =
    level === "red"
      ? "bg-risk-red/5 text-risk-red border-risk-red/20"
      : "bg-risk-amber/5 text-risk-amber border-risk-amber/20";
  const dotTone = level === "red" ? "bg-risk-red" : "bg-risk-amber";
  return (
    <div className="bg-white border border-ink-100 rounded-md overflow-hidden">
      <div className="px-2 py-1.5 flex gap-1.5 items-start">
        <span
          className={`inline-flex items-center gap-1 rounded-full px-1.5 py-0.5 text-[6px] font-bold border shrink-0 ${badgeTone}`}
        >
          <span className={`w-[3px] h-[3px] rounded-full ${dotTone}`} />
          {badge}
        </span>
        <div className="min-w-0">
          <b className="block text-[7.5px] font-extrabold">{title}</b>
          <p className="text-[6.5px] text-ink-500 leading-[1.5] mt-px">
            {summary}
          </p>
        </div>
        <span className="ml-auto text-[8px] text-ink-300 shrink-0">⌄</span>
      </div>
    </div>
  );
}

function ComparisonRow({
  tone,
  label,
  text,
}: {
  tone: "green" | "red" | "amber";
  label: string;
  text: string;
}) {
  const box =
    tone === "green"
      ? "bg-risk-green/5 border-risk-green/20"
      : tone === "red"
        ? "bg-risk-red/5 border-risk-red/20"
        : "bg-risk-amber/5 border-risk-amber/20";
  const head =
    tone === "green"
      ? "text-risk-green"
      : tone === "red"
        ? "text-risk-red"
        : "text-risk-amber";
  const dot =
    tone === "green"
      ? "bg-risk-green"
      : tone === "red"
        ? "bg-risk-red"
        : "bg-risk-amber";
  return (
    <div className={`rounded-[5px] px-1.5 py-1 border mb-[3px] ${box}`}>
      <div
        className={`flex items-center gap-1 text-[6px] font-bold mb-0.5 ${head}`}
      >
        <span className={`w-[3px] h-[3px] rounded-full ${dot}`} />
        {label}
      </div>
      <p className="text-[6px] text-ink-900 leading-[1.6]">{text}</p>
    </div>
  );
}

export function ReportScreenFigure() {
  return (
    <div
      data-testid="figure-report-screen"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_16px_38px_-22px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 border-b border-ink-100 px-2.5 py-1.5 flex items-center gap-1">
        <Dots />
        <span className="ml-2 text-[7px] text-ink-400">report/r-77b1</span>
      </div>
      <div className="p-3 bg-paper">
        <div className="flex justify-between items-start gap-2.5">
          <b className="text-[12px] font-extrabold tracking-[-0.028em] leading-[1.1]">
            표준근로계약서
          </b>
          <div className="text-right shrink-0">
            <div className="inline-flex items-center gap-1 text-[6.5px] font-bold text-risk-amber">
              <span className="w-1 h-1 rounded-full bg-risk-amber" />
              검토 권장
            </div>
            <div className="text-[6px] text-ink-400 mt-px">2026. 05. 15.</div>
          </div>
        </div>
        <p className="text-[7px] text-ink-500 mt-1 mb-2.5">
          위반 의심은 없으나, 표준과 차이가 있는 3개 조항을 확인하세요.
        </p>

        <div className="bg-white border border-ink-100 rounded-lg px-3 py-2.5 flex items-center justify-between gap-3 mb-3">
          <div className="flex items-baseline gap-1.5">
            <div className="text-[26px] font-extrabold tracking-[-0.035em] text-risk-amber leading-[0.9]">
              3
            </div>
            <div>
              <b className="block text-[8.5px] font-extrabold tracking-[-0.015em]">
                검토 권장 조항
              </b>
              <span className="block text-[6px] text-ink-500 mt-px">
                위반 의심은 없지만, 표준과 차이가 있는 항목이 있어요
              </span>
            </div>
          </div>
          <div className="flex gap-2.5">
            <MiniStat value="0" label="위반 의심" tone="muted" />
            <MiniStat value="7" label="표준 부합" tone="green" />
            <MiniStat value="2" label="기타" tone="neutral" />
          </div>
        </div>

        <div className="grid grid-cols-[1fr_1.25fr] gap-2">
          <div>
            <div className="flex justify-between items-center mb-1.5">
              <span className="text-[7.5px] font-extrabold">
                계약서 원본 (발췌)
              </span>
              <span className="text-[6px] text-ink-400">
                ‹ <b className="text-ink-700">1</b> / 3 ›
              </span>
            </div>
            <div className="bg-white border border-ink-100 rounded-lg px-2.5 py-2">
              <div className="text-center text-[6px] text-ink-300 mb-2">
                — 1 —
              </div>
              <div className="mb-2">
                <div className="text-[6.5px] font-bold text-ink-700 mb-[3px]">
                  제3조 (월 급여)
                </div>
                <div className="h-[3.5px] rounded-[2px] bg-ink-100 mb-[2.5px] w-[96%]" />
                <div className="h-[3.5px] rounded-[2px] bg-ink-100 mb-[2.5px] w-[88%]" />
                <div className="h-[3.5px] rounded-[2px] bg-ink-100 w-[60%]" />
              </div>
              <div className="mb-2">
                <div className="text-[6.5px] font-bold text-risk-amber mb-[3px]">
                  제8조 (경업금지)
                </div>
                <div className="h-[3.5px] rounded-[2px] bg-risk-amber/30 mb-[2.5px] w-[92%]" />
                <div className="h-[3.5px] rounded-[2px] bg-risk-amber/30 mb-[2.5px] w-[97%]" />
                <div className="h-[3.5px] rounded-[2px] bg-risk-amber/30 w-[71%]" />
              </div>
              <div>
                <div className="text-[6.5px] font-bold text-ink-700 mb-[3px]">
                  제9조 (해고 예고)
                </div>
                <div className="h-[3.5px] rounded-[2px] bg-ink-100 mb-[2.5px] w-[84%]" />
                <div className="h-[3.5px] rounded-[2px] bg-ink-100 w-[55%]" />
              </div>
            </div>
          </div>

          <div>
            <div className="flex justify-between items-center mb-1.5">
              <span className="text-[7.5px] font-extrabold">
                계약서 분석 정보
              </span>
              <span className="text-[6px] text-ink-400 bg-white border border-ink-100 rounded-full px-1.5 py-0.5">
                위험도순
              </span>
            </div>
            <div className="flex flex-col gap-1.5">
              <RiskCardRow
                level="amber"
                badge="표준과 상이"
                title="위약금 / 손해배상"
                summary="근로기준법 §20 위약금 예정 금지 조항과 차이가 있습니다."
              />

              <div className="bg-white border border-ink-300 rounded-md overflow-hidden">
                <div className="px-2 py-1.5 flex gap-1.5 items-start">
                  <span className="inline-flex items-center gap-1 rounded-full px-1.5 py-0.5 text-[6px] font-bold border shrink-0 bg-risk-amber/5 text-risk-amber border-risk-amber/20">
                    <span className="w-[3px] h-[3px] rounded-full bg-risk-amber" />
                    표준과 상이
                  </span>
                  <div className="min-w-0">
                    <b className="block text-[7.5px] font-extrabold">
                      경업금지 / 비밀유지
                    </b>
                    <p className="text-[6.5px] text-ink-500 leading-[1.5] mt-px">
                      경업금지 기간이 표준 권장 범위보다 길게 설정돼 있습니다.
                    </p>
                  </div>
                  <span className="ml-auto text-[8px] text-ink-300 shrink-0">
                    ⌃
                  </span>
                </div>
                <div className="border-t border-ink-100 bg-paper px-2 py-1.5">
                  <div className="border border-slate-200 bg-white rounded-[5px] px-1.5 py-1 mb-1.5">
                    <div className="text-[6px] font-bold text-ink-500 mb-1">
                      내 계약 본문
                    </div>
                    <div className="border-l-2 border-slate-300 pl-1.5">
                      <div className="h-[3.5px] rounded-[2px] bg-ink-100 mb-[2.5px] w-[94%]" />
                      <div className="h-[3.5px] rounded-[2px] bg-ink-100 w-[80%]" />
                    </div>
                    <p className="text-[6px] text-ink-500 leading-[1.5] mt-1">
                      퇴사 후 2년간 동종 업종 회사 취업 및 경쟁사 창업을 금지하고
                      위반 시 손해배상한다.
                    </p>
                  </div>
                  <ComparisonRow
                    tone="green"
                    label="표준 대비"
                    text="표준근로계약서는 경업금지 기간을 6개월~1년 수준으로 권장합니다."
                  />
                  <ComparisonRow
                    tone="red"
                    label="판례 대비"
                    text="기간 2년 이상의 광범위한 경업금지를 무효로 본 판례가 있습니다."
                  />
                  <ComparisonRow
                    tone="amber"
                    label="시장 통계 대비"
                    text="동종 업종 근로계약 다수는 경업금지 기간을 1년 이하로 정합니다."
                  />
                </div>
              </div>

              <RiskCardRow
                level="red"
                badge="판례상 위험"
                title="해고 예고 / 절차"
                summary="30일 전 예고·예고수당 규정과 차이가 있습니다."
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
