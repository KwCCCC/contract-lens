import { Loader2 } from "lucide-react";

import { AdminAuthGate } from "./AdminAuthGate";
import { AdminKpiCards } from "./AdminKpiCards";
import { CacheClearPanel } from "./CacheClearPanel";
import { DonutChart } from "./DonutChart";
import { PerApiStatsTable } from "./PerApiStatsTable";
import { RecentErrors } from "./RecentErrors";
import { useHealthSnapshot } from "./useHealthSnapshot";

function AdminDashboard() {
  const { data: snapshot, isLoading, error } = useHealthSnapshot();

  if (isLoading || !snapshot) {
    return (
      <div data-testid="admin-loading" className="text-center py-20">
        <Loader2 className="w-8 h-8 text-blue-700 animate-spin mx-auto mb-3" />
        <div className="text-sm text-slate-500">스냅샷 불러오는 중...</div>
      </div>
    );
  }

  const donutData = snapshot.per_api_stats.map((s) => ({
    label: s.api,
    value: s.total_cost_usd,
  }));

  return (
    <div data-testid="admin-dashboard" className="space-y-6">
      {error && (
        <div className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-md px-3 py-2">
          최근 fetch 실패 — 마지막 정상 응답 표시 중
        </div>
      )}
      <AdminKpiCards snapshot={snapshot} />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="bg-white border border-slate-200 rounded-lg p-5">
          <h3 className="text-sm font-semibold text-slate-700 uppercase tracking-wider mb-3">
            Upstage 비용 분포
          </h3>
          <div className="flex justify-center">
            <DonutChart data={donutData} />
          </div>
        </section>
        <section
          data-testid="per-api-table"
          className="bg-white border border-slate-200 rounded-lg p-5 overflow-x-auto"
        >
          <h3 className="text-sm font-semibold text-slate-700 uppercase tracking-wider mb-3">
            API 별 통계
          </h3>
          <PerApiStatsTable stats={snapshot.per_api_stats} />
        </section>
      </div>
      <section className="bg-white border border-slate-200 rounded-lg p-5">
        <RecentErrors errors={snapshot.recent_errors} />
      </section>
      <CacheClearPanel />
    </div>
  );
}

export function AdminPage() {
  return (
    <section data-testid="page-admin" className="max-w-6xl mx-auto px-6 py-8">
      <AdminAuthGate>
        <AdminDashboard />
      </AdminAuthGate>
    </section>
  );
}
