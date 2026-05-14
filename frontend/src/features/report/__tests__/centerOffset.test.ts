import { describe, expect, test } from "vitest";

import { centerOffset } from "../centerOffset";

describe("centerOffset", () => {
  test("target 을 스크롤 컨테이너 세로 중앙에 위치시키는 scrollTop", () => {
    // 컨테이너 높이 600, target 높이 40, target 이 컨테이너 기준 500px 지점
    // 중앙: 500 - (600 - 40) / 2 = 500 - 280 = 220
    expect(centerOffset(500, 0, 600, 40)).toBe(220);
  });

  test("containerTop 오프셋을 빼서 컨테이너 로컬 좌표로 환산", () => {
    expect(centerOffset(500, 100, 600, 40)).toBe(120);
  });

  test("상단 근처 target → 음수 반환 (scrollTo 가 0 으로 clamp)", () => {
    expect(centerOffset(10, 0, 600, 40)).toBe(-270);
  });
});
