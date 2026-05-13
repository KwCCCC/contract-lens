export type RecentError = {
  created_at: string;
  error_type: string;
  job_id: string;
  mode: string;
  stage: string;
};

export type PerApiStat = {
  api: string;
  stage: string;
  calls: number;
  avg_latency_ms: number;
  max_latency_ms: number;
  avg_tokens_in: number;
  avg_tokens_out: number;
  avg_cost_usd: number;
  total_cost_usd: number;
};

export type HealthSnapshot = {
  uptime_sec: number;
  running_jobs: number;
  total_cost_usd: number;
  done_jobs: number;
  cost_per_analysis_usd: number;
  recent_errors: RecentError[];
  per_api_stats: PerApiStat[];
};

export function hasRecentErrorWithin5Min(snapshot: HealthSnapshot): boolean {
  const fiveMinMs = 5 * 60 * 1000;
  const now = Date.now();
  return snapshot.recent_errors.some((e) => {
    const ts = new Date(e.created_at).getTime();
    if (Number.isNaN(ts)) return false;
    return now - ts <= fiveMinMs;
  });
}
