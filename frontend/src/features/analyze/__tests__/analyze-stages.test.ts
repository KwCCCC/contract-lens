import { describe, expect, test } from "vitest";

import {
  ANALYZE_STAGE_ORDER,
  ANALYZE_STAGE_LABEL,
  toAnalyzeStage,
  stageStatus,
} from "../analyze-stages";

describe("analyze-stages", () => {
  test("표시 단계는 6개, 순서 고정", () => {
    expect(ANALYZE_STAGE_ORDER).toEqual([
      "reading",
      "extracting",
      "classifying",
      "retrieving",
      "comparing",
      "assembling",
    ]);
  });

  test("queued/format/validate/parsing 은 reading 으로", () => {
    expect(toAnalyzeStage("queued")).toBe("reading");
    expect(toAnalyzeStage("format_conversion")).toBe("reading");
    expect(toAnalyzeStage("validate_post_conversion")).toBe("reading");
    expect(toAnalyzeStage("parsing")).toBe("reading");
  });

  test("classifying 과 retrieving 은 각자 별도 표시 단계", () => {
    expect(toAnalyzeStage("classifying")).toBe("classifying");
    expect(toAnalyzeStage("retrieving")).toBe("retrieving");
  });

  test("comparing/assembling/done 매핑", () => {
    expect(toAnalyzeStage("comparing")).toBe("comparing");
    expect(toAnalyzeStage("assembling")).toBe("assembling");
    expect(toAnalyzeStage("done")).toBe("done");
  });

  test("stageStatus — 현재 단계 기준으로 done/active/pending 분류", () => {
    expect(stageStatus("reading", "retrieving")).toBe("done");
    expect(stageStatus("retrieving", "retrieving")).toBe("active");
    expect(stageStatus("comparing", "retrieving")).toBe("pending");
  });

  test("stageStatus — current=done 이면 모든 단계 done", () => {
    expect(stageStatus("reading", "done")).toBe("done");
    expect(stageStatus("assembling", "done")).toBe("done");
  });

  test("ANALYZE_STAGE_LABEL — 6단계 한국어 라벨", () => {
    expect(ANALYZE_STAGE_LABEL.reading).toBe("문서 읽기");
    expect(ANALYZE_STAGE_LABEL.comparing).toBe("대조 분석");
  });
});
