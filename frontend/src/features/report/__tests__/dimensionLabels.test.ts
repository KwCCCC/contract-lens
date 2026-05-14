import { describe, expect, test } from "vitest";

import { clauseTitle } from "../dimensionLabels";

describe("clauseTitle", () => {
  test("단일 dimension key 를 한국어 라벨로 변환", () => {
    expect(clauseTitle(["annual_leave"])).toBe("연차유급휴가");
  });

  test("여러 dimension key 는 가운뎃점으로 join", () => {
    expect(clauseTitle(["penalty_predetermined", "non_compete"])).toBe(
      "위약금·손해배상 예정 · 경업금지",
    );
  });

  test("매핑에 없는 key 는 원본 key 를 그대로 노출", () => {
    expect(clauseTitle(["unknown_key"])).toBe("unknown_key");
  });

  test("빈 배열은 빈 문자열을 반환", () => {
    expect(clauseTitle([])).toBe("");
  });
});
