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

  test("ExtractionSlot shows the PII protection notice", () => {
    const text = render(<ExtractionSlot />).container.textContent ?? "";
    expect(text).toContain("항목 추출");
    expect(text).toContain("개인정보");
    expect(text).toContain("Information Extract");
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

  test("EvidenceMatchingSlot shows the fallback when totals are null", () => {
    const text = render(<EvidenceMatchingSlot itemsDone={null} itemsTotal={null} />).container.textContent ?? "";
    expect(text).toContain("근거 매칭");
    expect(text).toContain("근거 자료를 찾는 중");
  });
});
