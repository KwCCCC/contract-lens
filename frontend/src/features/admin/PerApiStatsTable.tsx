import { cn } from "@/lib/utils";

import type { PerApiStat } from "./types";

type Props = {
  stats: PerApiStat[];
};

function formatCurrency(usd: number): string {
  return `$${usd.toFixed(2)}`;
}

export function PerApiStatsTable({ stats }: Props) {
  if (stats.length === 0) {
    return (
      <div
        data-testid="per-api-stats-empty"
        className="text-xs text-slate-500 text-center py-10"
      >
        통계 없음
      </div>
    );
  }
  const maxLatency = Math.max(1, ...stats.map((s) => s.avg_latency_ms));
  return (
    <table data-testid="per-api-stats-table" className="w-full text-sm">
      <thead>
        <tr className="text-xs text-slate-500 uppercase tracking-wider text-left">
          <th className="py-2 pr-2">API</th>
          <th className="py-2 pr-2">Stage</th>
          <th className="py-2 pr-2 text-right">Calls</th>
          <th className="py-2 pr-2 text-right">Total cost</th>
          <th className="py-2 pr-2">avg latency</th>
        </tr>
      </thead>
      <tbody>
        {stats.map((s) => {
          const isDim = s.calls === 0;
          const pct = (s.avg_latency_ms / maxLatency) * 100;
          return (
            <tr
              key={`${s.api}-${s.stage}`}
              data-testid={`row-${s.api}`}
              data-dim={isDim ? "true" : "false"}
              className={cn(
                "border-t border-slate-100",
                isDim && "opacity-50 dim",
              )}
            >
              <td className="py-2 pr-2 text-slate-900">{s.api}</td>
              <td className="py-2 pr-2 text-slate-500">{s.stage}</td>
              <td className="py-2 pr-2 text-right tabular-nums">{s.calls}</td>
              <td className="py-2 pr-2 text-right tabular-nums">
                {formatCurrency(s.total_cost_usd)}
              </td>
              <td className="py-2 pr-2">
                <div className="h-1.5 bg-slate-100 rounded overflow-hidden">
                  <div
                    data-latency-bar
                    style={{ width: `${pct}%` }}
                    className="h-full bg-blue-600"
                  />
                </div>
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
