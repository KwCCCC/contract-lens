import { describe, expect, test } from "vitest";

import {
  SCENARIOS,
  browseScenarios,
  recommendedContent,
  recommendedScenario,
} from "../scenarios";

describe("SCENARIOS catalog", () => {
  test("2 시나리오 — 계약 후 전용", () => {
    expect(SCENARIOS).toHaveLength(2);
    expect(SCENARIOS.map((s) => s.id)).toEqual([
      "post-void",
      "post-renegotiate",
    ]);
  });

  test("추천 시나리오 1개", () => {
    expect(SCENARIOS.filter((s) => s.recommended)).toHaveLength(1);
  });
});

describe("recommendedScenario", () => {
  test("post-void (9,900원)", () => {
    const s = recommendedScenario();
    expect(s.id).toBe("post-void");
    expect(s.price).toBe(9900);
  });
});

describe("browseScenarios", () => {
  test("추천 제외 1개 (재협상)", () => {
    expect(browseScenarios().map((s) => s.id)).toEqual(["post-renegotiate"]);
  });
});

describe("recommendedContent", () => {
  test("riskCount 가 eyebrow·checklist 에 치환", () => {
    const c = recommendedContent(2);
    expect(c.price).toBe(9900);
    expect(c.eyebrow).toContain("2건");
    expect(c.h3).toBe("시정 요구 내용증명 만들기");
    expect(c.checklist).toHaveLength(3);
    expect(c.checklist[0]).toContain("2건");
  });
});
