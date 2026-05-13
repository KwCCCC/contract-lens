import type { components } from "@/api/openapi";

type ClauseCard = components["schemas"]["ClauseCard"];

export function ComparisonGrid({ clause }: { clause: ClauseCard }) {
  return (
    <div
      data-testid={`comparison-grid-${clause.id}`}
      className="text-sm text-slate-700"
    >
      비교 데이터 (T4-16)
    </div>
  );
}
