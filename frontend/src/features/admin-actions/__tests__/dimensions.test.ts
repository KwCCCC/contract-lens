import { describe, expect, test } from "vitest";

import type { components } from "@/api/openapi";

import {
  countContractRisks,
  countLaborWageRisks,
  hasContractRisk,
  hasLaborWageRisk,
} from "../dimensions";

type ClauseCard = components["schemas"]["ClauseCard"];
type ReportResponse = components["schemas"]["ReportResponse"];

const emptyComparisons: ClauseCard["comparisons"] = {
  precedent: { relevant: false },
  standard: { relevant: false },
  stat: { relevant: false },
};

const clauseRed = (dim: string): ClauseCard => ({
  id: "c",
  clause_order: 1,
  page: 1,
  dimension_keys: [dim as ClauseCard["dimension_keys"][number]],
  severity: "red",
  summary: "",
  source_text: "",
  paragraphs: [],
  commentary_text: "",
  comparisons: emptyComparisons,
  metadata: { has_table: false, has_stamp: false, has_handwriting: false },
});

const clauseGreen = (dim: string): ClauseCard => ({
  ...clauseRed(dim),
  severity: "green",
});

const report = (clauses: ClauseCard[]): ReportResponse => ({
  id: "r",
  created_at: "x",
  risk_summary: {
    level: "low",
    total_clauses: clauses.length,
    red_count: 0,
    amber_count: 0,
    green_count: clauses.length,
    score: 0,
  },
  clauses,
});

describe("hasLaborWageRisk", () => {
  test("true when wage_weekly_rest non-green present", () => {
    expect(
      hasLaborWageRisk(report([clauseRed("wage_weekly_rest")])),
    ).toBe(true);
  });

  test("false when only dismissal", () => {
    expect(hasLaborWageRisk(report([clauseRed("dismissal")]))).toBe(false);
  });

  test("false when green severity", () => {
    expect(
      hasLaborWageRisk(report([clauseGreen("wage_weekly_rest")])),
    ).toBe(false);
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
    expect(countLaborWageRisks(r)).toBe(2);
  });
});

describe("hasContractRisk", () => {
  test("true when any non-green clause present", () => {
    expect(hasContractRisk(report([clauseRed("dismissal")]))).toBe(true);
  });

  test("false when all clauses green", () => {
    expect(
      hasContractRisk(report([clauseGreen("wage_weekly_rest")])),
    ).toBe(false);
  });

  test("false when clauses empty", () => {
    expect(hasContractRisk(report([]))).toBe(false);
  });
});

describe("countContractRisks", () => {
  test("counts all non-green clauses regardless of dimension", () => {
    const r = report([
      clauseRed("dismissal"),
      clauseRed("non_compete"),
      clauseGreen("wage_weekly_rest"),
    ]);
    expect(countContractRisks(r)).toBe(2);
  });
});
