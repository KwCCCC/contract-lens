import { describe, expect, test } from "vitest";

import {
  SCENARIOS,
  browseScenarios,
  recommendedContent,
  recommendedScenario,
} from "../scenarios";

describe("SCENARIOS catalog", () => {
  test("5 시나리오 — 계약 전 3 / 계약 후 2", () => {
    expect(SCENARIOS).toHaveLength(5);
    expect(SCENARIOS.filter((s) => s.branch === "pre")).toHaveLength(3);
    expect(SCENARIOS.filter((s) => s.branch === "post")).toHaveLength(2);
  });

  test("분기별 추천 시나리오 1개씩", () => {
    expect(
      SCENARIOS.filter((s) => s.branch === "pre" && s.recommended),
    ).toHaveLength(1);
    expect(
      SCENARIOS.filter((s) => s.branch === "post" && s.recommended),
    ).toHaveLength(1);
  });
});

describe("recommendedScenario", () => {
  test("pre → pre-amend (5,000원)", () => {
    const s = recommendedScenario("pre");
    expect(s.id).toBe("pre-amend");
    expect(s.price).toBe(5000);
  });

  test("post → post-void (9,900원)", () => {
    const s = recommendedScenario("post");
    expect(s.id).toBe("post-void");
    expect(s.price).toBe(9900);
  });
});

describe("browseScenarios", () => {
  test("pre → 추천 제외 2개 (협상 도움 / 신고)", () => {
    expect(browseScenarios("pre").map((s) => s.id)).toEqual([
      "pre-negotiate",
      "pre-report",
    ]);
  });

  test("post → 추천 제외 1개 (재협상)", () => {
    expect(browseScenarios("post").map((s) => s.id)).toEqual([
      "post-renegotiate",
    ]);
  });
});

describe("recommendedContent", () => {
  test("pre — riskCount 가 eyebrow·checklist 에 치환", () => {
    const c = recommendedContent("pre", 3);
    expect(c.price).toBe(5000);
    expect(c.eyebrow).toContain("3건");
    expect(c.h3).toBe("조항 수정 요청서 만들기");
    expect(c.checklist).toHaveLength(3);
    expect(c.checklist[0]).toContain("3건");
  });

  test("post — 내용증명 카피", () => {
    const c = recommendedContent("post", 2);
    expect(c.price).toBe(9900);
    expect(c.eyebrow).toContain("2건");
    expect(c.h3).toBe("시정 요구 내용증명 만들기");
    expect(c.checklist[0]).toContain("2건");
  });
});
