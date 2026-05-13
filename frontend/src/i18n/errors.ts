import { ProblemError } from "@/api/problem";

export const FALLBACK: Readonly<Record<string, string>> = {
  validation_error: "요청 내용을 다시 확인해주세요.",
  unsupported_format: "지원하지 않는 파일 형식입니다.",
  unsupported_media_type: "파일 형식과 내용이 일치하지 않습니다.",
  payload_too_large: "파일이 너무 큽니다.",
  forbidden_origin: "허용되지 않은 접근입니다.",
  not_found: "요청한 자원을 찾을 수 없습니다.",
  conflict: "이미 처리가 완료되었습니다.",
  gone: "분석 결과가 만료되었습니다.",
  too_early: "분석이 아직 진행 중입니다. 잠시 후 다시 시도해 주세요.",
  analysis_no_clauses: "분석 가능한 조항을 찾지 못했습니다.",
  upstage_5xx: "Upstage API 호출에 실패했습니다. 잠시 후 다시 시도해 주세요.",
  upstage_parse_failed: "문서 파싱에 실패했습니다.",
  parse_timeout: "문서 파싱 시간이 초과되었습니다.",
  extract_schema_mismatch: "문서에서 필요한 정보를 추출하지 못했습니다.",
  classify_failed: "문서 분류에 실패했습니다.",
  chat_failed: "분석 해설 생성에 실패했습니다.",
  embed_failed: "검색 인덱스 처리에 실패했습니다.",
  internal_error: "서버 오류가 발생했습니다.",
  network_error: "네트워크 연결을 확인해주세요. 잠시 후 다시 시도해 주세요.",
  sse_malformed: "서버 응답 형식이 올바르지 않습니다. 새로고침 해주세요.",
  http_error: "예기치 못한 오류가 발생했습니다.",
};

const GENERIC_MESSAGE = "오류가 발생했습니다.";

export function errorMessage(e: ProblemError): string {
  const title = e.detail.title?.trim();
  if (title) return title;
  const code = e.detail.code;
  if (code && FALLBACK[code]) return FALLBACK[code]!;
  return GENERIC_MESSAGE;
}
