import { Card } from "@/components/ui/card";
import { cn } from "@/lib/utils";

import { hasRecentErrorWithin5Min, type HealthSnapshot } from "./types";

type Props = {
  snapshot: HealthSnapshot;
};

function formatCurrency(usd: number): string {
  return `$${usd.toFixed(2)}`;
}

export function AdminKpiCards({ snapshot }: Props) {
  const runningHighlight = snapshot.running_jobs >= 3;
  const errorFlag = hasRecentErrorWithin5Min(snapshot);

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      <Card
        data-testid="kpi-running"
        data-highlight={runningHighlight ? "true" : "false"}
        className={cn(
          "p-5 bg-white border border-slate-200 rounded-lg",
          runningHighlight && "border-amber-300 bg-amber-50 highlight",
        )}
      >
        <div className="text-xs text-slate-500 uppercase tracking-wider">
          실행 중 작업
        </div>
        <div className="text-3xl font-bold tabular-nums text-slate-900 mt-1">
          {snapshot.running_jobs}
        </div>
        {runningHighlight && (
          <div className="text-xs text-amber-700 mt-1">큐 적체 알람</div>
        )}
      </Card>

      <Card
        data-testid="kpi-total-cost"
        className="p-5 bg-white border border-slate-200 rounded-lg"
      >
        <div className="text-xs text-slate-500 uppercase tracking-wider">
          총 누적 비용
        </div>
        <div className="text-3xl font-bold tabular-nums text-slate-900 mt-1">
          {formatCurrency(snapshot.total_cost_usd)}
        </div>
        <div className="text-xs text-slate-500 mt-1">
          done {snapshot.done_jobs}건
        </div>
      </Card>

      <Card
        data-testid="kpi-cost-per-analysis"
        className="p-5 bg-white border border-slate-200 rounded-lg"
      >
        <div className="text-xs text-slate-500 uppercase tracking-wider">
          분석 1건당 평균
        </div>
        <div className="text-3xl font-bold tabular-nums text-slate-900 mt-1">
          {formatCurrency(snapshot.cost_per_analysis_usd)}
        </div>
        {errorFlag && (
          <div
            data-testid="kpi-error-flag"
            className="text-xs text-red-700 mt-1 font-semibold"
          >
            최근 5분 내 오류 발생
          </div>
        )}
      </Card>
    </div>
  );
}
