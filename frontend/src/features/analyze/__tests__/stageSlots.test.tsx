import { render } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { DocumentReadingSlot } from "../slots/DocumentReadingSlot";
import { EvidenceMatchingSlot } from "../slots/EvidenceMatchingSlot";
import { ExtractionSlot } from "../slots/ExtractionSlot";
import { ReportAssemblySlot } from "../slots/ReportAssemblySlot";

describe("stage slots", () => {
  test("DocumentReadingSlot names the tech and stage", () => {
    const text = render(<DocumentReadingSlot />).container.textContent ?? "";
    expect(text).toContain("문서 읽기");
    expect(text).toContain("Document Parse");
  });

  test("DocumentReadingSlot renders page chips and a parse subtrail", () => {
    const { container } = render(<DocumentReadingSlot />);
    expect(container.querySelectorAll(".pages .page").length).toBeGreaterThanOrEqual(3);
    const text = container.textContent ?? "";
    expect(text).toContain("페이지 레이아웃 인식");
    expect(text).toContain("표 구조 추출");
    expect(text).toContain("조항 경계 분할");
  });

  test("ExtractionSlot shows the PII protection notice", () => {
    const text = render(<ExtractionSlot />).container.textContent ?? "";
    expect(text).toContain("항목 추출");
    expect(text).toContain("개인정보");
    expect(text).toContain("Information Extract");
  });

  test("ExtractionSlot renders an extracted field grid and PII counts", () => {
    const { container } = render(<ExtractionSlot />);
    expect(container.querySelectorAll(".fields .field").length).toBe(6);
    expect(container.querySelectorAll(".fields .field.masked .redacted").length).toBeGreaterThan(0);
    const text = container.textContent ?? "";
    expect(text).toContain("개인정보 6건");
    expect(text).toContain("이름 2");
    expect(text).toContain("주소 1");
    expect(text).toContain("연락처 2");
    expect(text).toContain("주민번호 1");
  });

  test("EvidenceMatchingSlot shows retrieval progress", () => {
    const text = render(<EvidenceMatchingSlot itemsDone={7} itemsTotal={12} />).container.textContent ?? "";
    expect(text).toContain("근거 매칭");
    expect(text).toContain("7");
    expect(text).toContain("12");
  });

  test("ReportAssemblySlot names Solar Pro 3", () => {
    const text = render(<ReportAssemblySlot />).container.textContent ?? "";
    expect(text).toContain("리포트 정리");
    expect(text).toContain("Solar Pro 3");
  });

  test("ReportAssemblySlot renders an assembly subtrail", () => {
    const { container } = render(<ReportAssemblySlot />);
    expect(container.querySelectorAll(".subtrail li").length).toBe(3);
    const text = container.textContent ?? "";
    expect(text).toContain("위험도별 조항 정렬");
    expect(text).toContain("4단 비교");
    expect(text).toContain("한국어 해설");
  });

  test("EvidenceMatchingSlot shows the fallback when totals are null", () => {
    const text = render(<EvidenceMatchingSlot itemsDone={null} itemsTotal={null} />).container.textContent ?? "";
    expect(text).toContain("근거 매칭");
    expect(text).toContain("근거 자료를 찾는 중");
  });

  test("EvidenceMatchingSlot renders a retrieval subtrail and source pills", () => {
    const { container } = render(<EvidenceMatchingSlot itemsDone={7} itemsTotal={12} />);
    expect(container.querySelectorAll(".src-pills .src-pill").length).toBeGreaterThanOrEqual(4);
    const text = container.textContent ?? "";
    expect(text).toContain("조항 토픽 분류");
    expect(text).toContain("근거 자료 검색");
    expect(text).toContain("표준계약서");
    expect(text).toContain("판례");
  });
});
