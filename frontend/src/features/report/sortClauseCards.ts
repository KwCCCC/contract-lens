import type { components } from "@/api/openapi";

type ClauseCard = components["schemas"]["ClauseCard"];

export type SortMode = "severity" | "clause_order";

const SEVERITY_ORDER: Record<"red" | "amber", number> = { red: 0, amber: 1 };

export function sortClauseCards(clauses: ClauseCard[], mode: SortMode): ClauseCard[] {
  if (mode === "severity") {
    return [...clauses].sort(
      (a, b) =>
        (SEVERITY_ORDER[a.severity as "red" | "amber"] ?? 2) -
          (SEVERITY_ORDER[b.severity as "red" | "amber"] ?? 2) ||
        a.clause_order - b.clause_order,
    );
  }
  return [...clauses].sort((a, b) => a.clause_order - b.clause_order);
}
