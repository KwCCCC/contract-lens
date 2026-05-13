import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MissionSection } from "../MissionSection";

describe("MissionSection", () => {
  it("renders wrapper with data-testid='mission-section'", () => {
    render(<MissionSection />);
    expect(screen.getByTestId("mission-section")).toBeInTheDocument();
  });

  it("renders eyebrow '왜 만들었나 · Problem'", () => {
    render(<MissionSection />);
    expect(screen.getByText("왜 만들었나 · Problem")).toBeInTheDocument();
  });

  it("renders h2 with normal lead + em '가장 무방비합니다.'", () => {
    render(<MissionSection />);
    const h2 = screen.getByRole("heading", { level: 2 });
    expect(h2).toHaveTextContent("근로계약, 가장 자주 맺지만");
    expect(h2).toHaveTextContent("가장 무방비합니다.");
    const em = within(h2).getByText("가장 무방비합니다.");
    expect(em.tagName).toBe("EM");
  });

  it.each([
    ["mission-tile-01", "01", "2조 678", "억 원", "2025년 임금체불 신고액 · 3년 연속 사상 최대"],
    ["mission-tile-02", "02", "1만 9,577", "건", "연간 부당해고 구제신청"],
    ["mission-tile-03", "03", "26.9", "%", "부당해고 인정률 · 4건 중 1건만 인정"],
    ["mission-tile-04", "04", "50", "%↑", "매년 5인 미만 사업장 사유로 각하 증가"],
  ])(
    "tile %s shows index %s, num %s, unit %s, label %s",
    (testid, index, num, unit, label) => {
      render(<MissionSection />);
      const tile = screen.getByTestId(testid);
      expect(within(tile).getByText(index)).toBeInTheDocument();
      expect(within(tile).getByText(num)).toBeInTheDocument();
      expect(within(tile).getByText(unit)).toBeInTheDocument();
      expect(within(tile).getByText(label)).toBeInTheDocument();
    },
  );

  it("renders closing bold lede '계약서가 있다면 차이부터 확인하세요.'", () => {
    render(<MissionSection />);
    const bold = screen.getByText("계약서가 있다면 차이부터 확인하세요.");
    expect(bold).toBeInTheDocument();
    expect(bold.tagName).toBe("STRONG");
  });

  it("renders closing follow-up body + disclaimer", () => {
    render(<MissionSection />);
    expect(
      screen.getByText(
        /표준·통계·판례와 조항별로 맞춰 차이만 추려 드립니다\. 위법 여부는 가리지 않습니다\./,
      ),
    ).toBeInTheDocument();
  });

  it("renders source chip '고용노동부 · 중앙노동위원회'", () => {
    render(<MissionSection />);
    expect(screen.getByText("고용노동부 · 중앙노동위원회")).toBeInTheDocument();
  });
});
