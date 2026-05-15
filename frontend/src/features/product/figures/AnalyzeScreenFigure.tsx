function Dots() {
  return (
    <div className="flex gap-1 items-center">
      <span className="w-1.5 h-1.5 rounded-full bg-[#f87171]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#fbbf24]" />
      <span className="w-1.5 h-1.5 rounded-full bg-[#34d399]" />
    </div>
  );
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <div className="text-[6.5px] uppercase tracking-wide text-ink-400 mt-2 mb-1">{children}</div>
  );
}

const COMPLETED_BADGE =
  "text-[6.5px] font-bold text-risk-green bg-riskBg-green border border-emerald-100 rounded-sm px-2 py-0.5";

interface AgentDot {
  id: string;
  name: string;
  status: "done" | "running" | "pending";
}

const AGENT_DOTS: AgentDot[] = [
  { id: "a", name: "기준 검토", status: "done" },
  { id: "b", name: "사례 검토", status: "done" },
  { id: "judge", name: "종합 검토", status: "running" },
  { id: "verifier", name: "검증", status: "pending" },
];

export function AnalyzeScreenFigure() {
  return (
    <div
      data-testid="figure-analyze-screen"
      className="bg-white border border-ink-100 rounded-lg overflow-hidden shadow-[0_16px_38px_-22px_rgba(15,23,42,0.45)]"
    >
      <div className="bg-slate-100 border-b border-ink-100 px-2.5 py-1.5 flex items-center gap-1">
        <Dots />
        <span className="ml-2 text-[7px] text-ink-400">analyze/a3f2-9c</span>
      </div>
      <div className="p-2.5">
        <div className="flex items-baseline justify-between mb-0.5">
          <b className="text-[9px] text-ink-900">표준계약서·판례 대조</b>
          <span className="text-[7px] text-cta-700 font-bold num-mono">1 / 3 조항 · 동시 3</span>
        </div>

        <div className="relative h-[3px] rounded-full bg-ink-100 overflow-hidden mb-0.5">
          <div
            className="absolute inset-y-0 left-0 rounded-full bg-cta-700"
            style={{ width: "33%" }}
          />
        </div>

        <SectionLabel>완료</SectionLabel>
        <div className="flex items-center justify-between text-[7.5px] py-1 border-b border-ink-200/60 text-ink-700">
          <span>제3조 보증금</span>
          <span className={COMPLETED_BADGE}>검토 완료</span>
        </div>

        <SectionLabel>검토 중 · 1</SectionLabel>
        <div className="border border-ink-200 rounded-md px-2 py-1.5 bg-white">
          <div className="text-[8px] font-bold text-ink-900 mb-1">제4조 위약금</div>
          <div className="flex gap-1.5 items-center mb-1.5">
            {AGENT_DOTS.map((ag) => (
              <div key={ag.id} className="flex items-center gap-[3px]">
                <span
                  className={[
                    "w-1 h-1 rounded-full shrink-0",
                    ag.status === "done"
                      ? "bg-risk-green"
                      : ag.status === "running"
                        ? "bg-cta-700 ring-1 ring-cta-700/30"
                        : "bg-ink-300",
                  ].join(" ")}
                />
                <span className="text-[5.5px] text-ink-500">{ag.name}</span>
              </div>
            ))}
          </div>
          <p className="text-[6.5px] text-ink-700 leading-snug truncate">
            표준계약서 제12조와 비교 시 위약금 비율이 통상 범위를 상회합니다.
          </p>
        </div>

        <SectionLabel>대기</SectionLabel>
        <div className="text-[6.5px] text-ink-400">
          제5조 갱신, 제6조 수선의무 — 2개 조항 대기 중
        </div>
      </div>
    </div>
  );
}
