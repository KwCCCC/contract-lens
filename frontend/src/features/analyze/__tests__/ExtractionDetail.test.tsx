import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { ExtractionDetail } from "../stages/ExtractionDetail";

describe("ExtractionDetail", () => {
  test("기술 배지와 PII 안내를 렌더", () => {
    const text = render(<ExtractionDetail />).container.textContent ?? "";
    expect(text).toContain("Upstage Information Extract");
    expect(text).toContain("개인정보");
  });

  test("필드 그리드 6칸 + PII 필드는 마스킹 표시", () => {
    const { container } = render(<ExtractionDetail />);
    expect(container.querySelectorAll("[data-testid='extract-field']")).toHaveLength(6);
    expect(container.querySelectorAll("[data-testid='masked-value']").length).toBeGreaterThan(0);
  });

  test("PII 보호 칩 — 이름·주소·연락처", () => {
    const text = render(<ExtractionDetail />).container.textContent ?? "";
    expect(text).toContain("이름");
    expect(text).toContain("주소");
    expect(text).toContain("연락처");
  });

  test("가짜 실명을 본문에 노출하지 않음 (마스킹만)", () => {
    const text = render(<ExtractionDetail />).container.textContent ?? "";
    // 사용자/근로자 칸은 ███ 로만 — 구체 가짜 이름 금지
    expect(text).not.toMatch(/홍길동|김철수/);
  });
});

describe("ExtractionDetail motion", () => {
  test("pending 필드 안에 al-typing span 존재", () => {
    const { container } = render(<ExtractionDetail />);
    expect(container.querySelector(".al-typing")).not.toBeNull();
  });

  test("마스킹 필드는 al-mask-wipe + data-plain + data-mask 갖춤", () => {
    const { container } = render(<ExtractionDetail />);
    const masks = Array.from(container.querySelectorAll(".al-mask-wipe"));
    expect(masks.length).toBeGreaterThanOrEqual(2);
    masks.forEach((m) => {
      expect(m.getAttribute("data-plain")).toBeTruthy();
      expect(m.getAttribute("data-mask")).toBeTruthy();
    });
  });

  test("개인정보 알림 박스에 al-breathe 클래스 부여", () => {
    const { container } = render(<ExtractionDetail />);
    const breathe = container.querySelector(".al-breathe");
    expect(breathe).not.toBeNull();
    expect(breathe?.textContent ?? "").toContain("개인정보");
  });
});
