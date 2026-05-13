import { ProblemError } from "@/api/problem";

const FALLBACK: Record<string, string> = {
  network_error: "네트워크 연결을 확인해주세요. 잠시 후 다시 시도해 주세요.",
  sse_malformed: "서버 응답 형식이 올바르지 않습니다. 새로고침 해주세요.",
  http_error: "예기치 못한 오류가 발생했습니다.",
  forbidden_origin: "허용되지 않은 접근입니다.",
  not_found: "요청한 자원을 찾을 수 없습니다.",
  gone: "분석 결과가 만료되었습니다.",
  unsupported_format: "지원하지 않는 파일 형식입니다.",
  unsupported_media_type: "파일 형식과 내용이 일치하지 않습니다.",
  payload_too_large: "파일이 너무 큽니다.",
  validation_error: "요청 내용을 다시 확인해주세요.",
  internal_error: "서버 오류가 발생했습니다.",
};

export const errorMessage = (e: ProblemError): string => {
  const title = e.detail.title?.trim();
  if (title) return title;
  return FALLBACK[e.detail.code] ?? "오류가 발생했습니다.";
};
