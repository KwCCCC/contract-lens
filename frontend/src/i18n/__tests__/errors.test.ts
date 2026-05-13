import { describe, expect, test } from "vitest";

import { ProblemError, type ProblemDetails } from "@/api/problem";

import { FALLBACK, errorMessage } from "../errors";

const ALL_CODES = [
  "validation_error",
  "unsupported_format",
  "unsupported_media_type",
  "payload_too_large",
  "forbidden_origin",
  "not_found",
  "conflict",
  "gone",
  "too_early",
  "analysis_no_clauses",
  "upstage_5xx",
  "upstage_parse_failed",
  "parse_timeout",
  "extract_schema_mismatch",
  "classify_failed",
  "chat_failed",
  "embed_failed",
  "internal_error",
  "network_error",
  "sse_malformed",
  "http_error",
] as const;

function makeError(detail: Partial<ProblemDetails> & { code: string }): ProblemError {
  return new ProblemError({
    type: "about:blank",
    title: "",
    status: 500,
    ...detail,
  } as ProblemDetails);
}

describe("errors.errorMessage", () => {
  test("FALLBACK 에 21 종 code 모두 매핑 존재", () => {
    for (const code of ALL_CODES) {
      expect(FALLBACK[code]).toBeDefined();
      expect(FALLBACK[code]!.length).toBeGreaterThan(0);
    }
    expect(Object.keys(FALLBACK)).toHaveLength(ALL_CODES.length);
  });

  test("server title 우선 (title 비어있지 않으면 그대로 반환)", () => {
    const e = makeError({ title: "커스텀 제목입니다", code: "gone" });
    expect(errorMessage(e)).toBe("커스텀 제목입니다");
  });

  test("title 없을 때 FALLBACK[code] 반환", () => {
    const e = makeError({ title: "", code: "payload_too_large" });
    expect(errorMessage(e)).toBe(FALLBACK.payload_too_large);
  });

  test("title 공백만 있을 때도 FALLBACK[code] 반환", () => {
    const e = makeError({ title: "   ", code: "gone" });
    expect(errorMessage(e)).toBe(FALLBACK.gone);
  });

  test("unknown code → generic message", () => {
    const e = makeError({ title: "", code: "nonsense_xxx" });
    expect(errorMessage(e)).toBe("오류가 발생했습니다.");
  });

  test("매핑 메시지 snapshot stable", () => {
    expect(FALLBACK).toMatchSnapshot();
  });
});
