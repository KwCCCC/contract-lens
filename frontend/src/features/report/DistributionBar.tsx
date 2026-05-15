import type { components } from "@/api/openapi";
import { cn } from "@/lib/utils";

type DistributionPoint = components["schemas"]["DistributionPoint"];

const TRACK_BG: Record<"green" | "amber" | "red", string> = {
  green: "bg-emerald-100",
  amber: "bg-amber-100",
  red: "bg-red-100",
};

const FILL_BG_USER: Record<"green" | "amber" | "red", string> = {
  green: "bg-risk-green",
  amber: "bg-risk-amber",
  red: "bg-risk-red",
};

const FILL_BG_DIM: Record<"green" | "amber" | "red", string> = {
  green: "bg-risk-green/60",
  amber: "bg-risk-amber/60",
  red: "bg-risk-red/60",
};

export function DistributionBar({ points }: { points: DistributionPoint[] }) {
  return (
    <div data-testid="distribution-bar" className="space-y-1.5 mt-3">
      {points.map((p, idx) => {
        const sev = p.severity as "green" | "amber" | "red";
        const fillClass = p.is_user_position ? FILL_BG_USER[sev] : FILL_BG_DIM[sev];
        return (
          <div key={idx} className="flex items-center gap-2">
            <span
              className={cn(
                "text-xs w-28 shrink-0",
                p.is_user_position
                  ? "text-risk-red font-semibold"
                  : "text-ink-500",
              )}
            >
              {p.label}
            </span>
            <div className={cn("flex-1 h-2 rounded-full overflow-hidden", TRACK_BG[sev])}>
              <div
                data-testid={`bar-fill-${idx}`}
                className={cn("h-full rounded-full", fillClass)}
                style={{ width: `${p.value_pct}%` }}
              />
            </div>
            <span
              className={cn(
                "text-xs text-right",
                p.is_user_position
                  ? "text-risk-red font-semibold w-24"
                  : "text-ink-700 w-10",
              )}
            >
              {p.value_pct.toFixed(1)}%{p.is_user_position && " ← 본 계약"}
            </span>
          </div>
        );
      })}
    </div>
  );
}
