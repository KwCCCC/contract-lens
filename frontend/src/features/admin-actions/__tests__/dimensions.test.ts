import { describe, expect, test } from "vitest";

import { countLaborWageRisks, hasLaborWageRisk } from "../dimensions";

const clauseRed = (dim: string) => ({
  id: "c",
  clause_order: 1,
  page: 1,
  dimension_keys: [dim],
  severity: "red" as const,
  summary: "",
  source_text: "",
  paragraphs: [],
  commentary_text: "",
  comparisons: {} as any,
  metadata: { has_table: false, has_stamp: false, has_handwriting: false },
});

const clauseGreen = (dim: string) => ({ ...clauseRed(dim), severity: "green" as const });

const report = (clauses: any[]) => ({
  id: "r",
  created_at: "x",
  risk_summary: {} as any,
  clauses,
});

describe("hasLaborWageRisk", () => {
  test("true when wage_weekly_rest non-green present", () => {
    expect(hasLaborWageRisk(report([clauseRed("wage_weekly_rest")]) as any)).toBe(true);
  });

  test("false when only dismissal", () => {
    expect(hasLaborWageRisk(report([clauseRed("dismissal")]) as any)).toBe(false);
  });

  test("false when green severity", () => {
    expect(hasLaborWageRisk(report([clauseGreen("wage_weekly_rest")]) as any)).toBe(false);
  });
});

describe("countLaborWageRisks", () => {
  test("counts only labor wage non-green", () => {
    const r = report([
      clauseRed("wage_weekly_rest"),
      clauseRed("severance_pay"),
      clauseRed("dismissal"),
      clauseGreen("overtime_premium"),
    ]);
    expect(countLaborWageRisks(r as any)).toBe(2);
  });
});
