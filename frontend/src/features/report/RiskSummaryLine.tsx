import type { components } from "@/api/openapi";

type RiskSummary = components["schemas"]["RiskSummary"];

export function RiskSummaryLine({ summary }: { summary: RiskSummary }) {
  const violation = summary.red_count + summary.amber_count;
  return (
    <p
      data-testid="risk-summary-line"
      className="text-sm text-slate-700 mt-2 leading-6"
    >
      <span className="font-semibold tabular-nums">{summary.total_clauses}</span>
      <span className="text-slate-500">개 조항 검토</span>
      <span className="mx-2 text-slate-400">·</span>
      {violation > 0 ? (
        <>
          <span className="text-red-700 font-semibold tabular-nums">
            위반 {violation}
          </span>
          <span className="text-slate-400 mx-1">(</span>
          <span className="text-red-700 tabular-nums">red {summary.red_count}</span>
          <span className="text-slate-400 mx-1">·</span>
          <span className="text-amber-700 tabular-nums">
            amber {summary.amber_count}
          </span>
          <span className="text-slate-400 mx-1">)</span>
        </>
      ) : (
        <span className="text-emerald-700 font-semibold">위반 0</span>
      )}
      <span className="mx-2 text-slate-400">·</span>
      <span className="text-emerald-700 tabular-nums">
        부합 {summary.green_count}
      </span>
    </p>
  );
}
