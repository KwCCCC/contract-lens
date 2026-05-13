import type { components } from "@/api/openapi";

type RiskSummary = components["schemas"]["RiskSummary"];

function Stat({
  value,
  label,
  tone,
}: {
  value: number;
  label: string;
  tone: "red" | "amber" | "green" | "neutral";
}) {
  const valueTone = {
    red: "text-risk-red",
    amber: "text-risk-amber",
    green: "text-risk-green",
    neutral: "text-ink-900",
  }[tone];
  return (
    <div className="flex flex-col items-start gap-1 min-w-[72px]">
      <span className="font-mono text-[10px] uppercase tracking-[0.18em] text-ink-300">
        {label}
      </span>
      <span className={`text-[28px] leading-none font-extrabold tabular-nums tracking-[-0.03em] ${valueTone}`}>
        {value}
      </span>
    </div>
  );
}

export function RiskSummaryLine({ summary }: { summary: RiskSummary }) {
  return (
    <div
      data-testid="risk-summary-line"
      className="mt-7 grid grid-cols-4 gap-6 max-w-md"
    >
      <Stat value={summary.total_clauses} label="조항" tone="neutral" />
      <Stat value={summary.red_count} label="위반" tone="red" />
      <Stat value={summary.amber_count} label="주의" tone="amber" />
      <Stat value={summary.green_count} label="부합" tone="green" />
    </div>
  );
}
