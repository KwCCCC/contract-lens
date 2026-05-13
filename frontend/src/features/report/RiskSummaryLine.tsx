import type { components } from "@/api/openapi";

type RiskSummary = components["schemas"]["RiskSummary"];
type Mode = "red" | "amber" | "green";

function pickMode(s: RiskSummary): Mode {
  if (s.red_count > 0) return "red";
  if (s.amber_count > 0) return "amber";
  return "green";
}

function MiniStat({
  value,
  label,
  tone,
}: {
  value: number;
  label: string;
  tone: "red" | "amber" | "green" | "neutral" | "muted";
}) {
  const valueTone = {
    red: "text-risk-red",
    amber: "text-risk-amber",
    green: "text-risk-green",
    neutral: "text-ink-900",
    muted: "text-ink-300",
  }[tone];
  const labelTone = tone === "muted" ? "text-ink-300" : "text-ink-500";
  return (
    <div className="text-right">
      <div className={`text-[20px] font-bold leading-none tabular-nums ${valueTone}`}>
        {value}
      </div>
      <div className={`text-xs mt-1 ${labelTone}`}>{label}</div>
    </div>
  );
}

function CheckIcon() {
  return (
    <div className="w-14 h-14 rounded-full bg-risk-green/10 text-risk-green flex items-center justify-center flex-shrink-0">
      <svg viewBox="0 0 24 24" fill="none" className="w-7 h-7">
        <path
          d="M5 13l4 4L19 7"
          stroke="currentColor"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

export function RiskSummaryLine({ summary }: { summary: RiskSummary }) {
  const mode = pickMode(summary);
  const other = Math.max(
    0,
    summary.total_clauses - summary.red_count - summary.amber_count - summary.green_count,
  );

  return (
    <div
      data-testid="risk-summary-line"
      data-mode={mode}
      className="bg-white border border-ink-100 rounded-[14px] px-7 py-6 flex items-center justify-between gap-8 flex-wrap"
    >
      <div className="flex items-baseline gap-3.5">
        {mode === "red" && (
          <>
            <div className="text-[56px] font-extrabold leading-none tracking-[-0.035em] tabular-nums text-risk-red">
              {summary.red_count}
            </div>
            <div>
              <div className="text-[17px] font-bold text-ink-900 -tracking-[0.015em]">
                위반 의심 조항
              </div>
              <div className="text-[13px] text-ink-500 mt-0.5">
                전체 {summary.total_clauses}개 조항 중
              </div>
            </div>
          </>
        )}
        {mode === "amber" && (
          <>
            <div className="text-[56px] font-extrabold leading-none tracking-[-0.035em] tabular-nums text-risk-amber">
              {summary.amber_count}
            </div>
            <div>
              <div className="text-[17px] font-bold text-ink-900 -tracking-[0.015em]">
                검토 권장 조항
              </div>
              <div className="text-[13px] text-ink-500 mt-0.5">
                위반 의심은 없지만, 표준과 차이가 있는 항목이 있어요
              </div>
            </div>
          </>
        )}
        {mode === "green" && (
          <>
            <CheckIcon />
            <div>
              <div className="text-[17px] font-bold text-ink-900 -tracking-[0.015em]">
                표준에 부합하는 계약입니다
              </div>
              <div className="text-[13px] text-ink-500 mt-0.5">
                위반 의심·검토 권장 항목 없음 · 전체 {summary.total_clauses}개 조항
              </div>
            </div>
          </>
        )}
      </div>

      <div className="flex gap-7">
        {mode === "red" && (
          <>
            <MiniStat value={summary.amber_count} label="검토 권장" tone="amber" />
            <MiniStat value={summary.green_count} label="표준 부합" tone="green" />
            <MiniStat value={other} label="기타" tone="neutral" />
          </>
        )}
        {mode === "amber" && (
          <>
            <MiniStat value={0} label="위반 의심" tone="muted" />
            <MiniStat value={summary.green_count} label="표준 부합" tone="green" />
            <MiniStat value={other} label="기타" tone="neutral" />
          </>
        )}
        {mode === "green" && (
          <>
            <MiniStat value={0} label="위반 의심" tone="muted" />
            <MiniStat value={0} label="검토 권장" tone="muted" />
            <MiniStat value={summary.green_count} label="표준 부합" tone="green" />
          </>
        )}
      </div>
    </div>
  );
}
