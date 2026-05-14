import type { components } from "@/api/openapi";

type Report = components["schemas"]["ReportResponse"];

export function hasContractRisk(report: Report): boolean {
  return report.clauses.some((c) => c.severity !== "green");
}

export function countContractRisks(report: Report): number {
  return report.clauses.filter((c) => c.severity !== "green").length;
}
