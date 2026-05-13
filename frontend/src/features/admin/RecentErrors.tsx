import type { RecentError } from "./types";

const FIVE_MIN_MS = 5 * 60 * 1000;

type Props = {
  errors: RecentError[];
};

function within5min(e: RecentError, now: number): boolean {
  const ts = new Date(e.created_at).getTime();
  if (Number.isNaN(ts)) return false;
  return now - ts <= FIVE_MIN_MS;
}

export function RecentErrors({ errors }: Props) {
  const now = Date.now();
  const recent = errors.filter((e) => within5min(e, now));
  if (recent.length === 0) {
    return (
      <div
        data-testid="recent-errors-empty"
        className="text-xs text-slate-500 text-center py-6"
      >
        최근 에러 없음
      </div>
    );
  }
  const byType = new Map<string, number>();
  for (const e of recent) {
    byType.set(e.error_type, (byType.get(e.error_type) ?? 0) + 1);
  }
  const sorted = Array.from(byType.entries()).sort((a, b) => b[1] - a[1]);

  return (
    <div data-testid="recent-errors" className="space-y-2">
      <div className="text-xs text-slate-500 uppercase tracking-wider">
        최근 5분 에러 ({recent.length})
      </div>
      <ul className="space-y-1.5">
        {sorted.map(([type, count]) => (
          <li
            key={type}
            data-testid={`recent-error-${type}`}
            className="flex items-center justify-between rounded-md border border-red-100 bg-red-50 px-3 py-1.5 text-sm"
          >
            <span className="font-mono text-red-700">{type}</span>
            <span className="text-slate-500 tabular-nums">× {count}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
