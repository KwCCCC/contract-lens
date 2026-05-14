import type { components } from "@/api/openapi";

type Report = components["schemas"]["ReportResponse"];

export const LABOR_WAGE_DIMENSIONS = [
  "wage_weekly_rest",
  "severance_pay",
  "overtime_premium",
] as const;

export function hasLaborWageRisk(report: Report): boolean {
  return report.clauses.some(
    (c) =>
      c.severity !== "green" &&
      c.dimension_keys.some((k) =>
        (LABOR_WAGE_DIMENSIONS as readonly string[]).includes(k),
      ),
  );
}

export function countLaborWageRisks(report: Report): number {
  return report.clauses.filter(
    (c) =>
      c.severity !== "green" &&
      c.dimension_keys.some((k) =>
        (LABOR_WAGE_DIMENSIONS as readonly string[]).includes(k),
      ),
  ).length;
}

export function hasContractRisk(report: Report): boolean {
  return report.clauses.some((c) => c.severity !== "green");
}

export function countContractRisks(report: Report): number {
  return report.clauses.filter((c) => c.severity !== "green").length;
}
