import type { JobStage } from "@/features/analyze/state";

export const STAGE_LABEL_FALLBACK: Record<JobStage, string> = {
  queued: "분석 요청 접수",
  format_conversion: "문서 형식 변환 중",
  validate_post_conversion: "변환 무결성 검증 중",
  parsing: "표·조항 구조 인식 중",
  extracting: "근로 조건 항목 추출 중",
  classifying: "조항 토픽 분류 중",
  retrieving: "표준조항·판례·업종 통계 매칭 중",
  comparing: "표준·판례 대비 차이 해석 중",
  assembling: "분석 리포트 정리 중",
  done: "분석 완료",
};

export type DisplayStage =
  | "prep"
  | "reading"
  | "extracting"
  | "matching"
  | "comparing"
  | "assembling"
  | "done";

export const DISPLAY_STAGE_LABEL: Record<DisplayStage, string> = {
  prep: "준비 중",
  reading: "문서 읽기",
  extracting: "항목 추출",
  matching: "근거 매칭",
  comparing: "표준·판례 대조",
  assembling: "리포트 정리",
  done: "분석 완료",
};

export const DISPLAY_STAGE_ORDER: DisplayStage[] = [
  "reading",
  "extracting",
  "matching",
  "comparing",
  "assembling",
];

export function toDisplayStage(stage: JobStage): DisplayStage {
  switch (stage) {
    case "queued":
    case "format_conversion":
    case "validate_post_conversion":
      return "prep";
    case "parsing":
      return "reading";
    case "extracting":
      return "extracting";
    case "classifying":
    case "retrieving":
      return "matching";
    case "comparing":
      return "comparing";
    case "assembling":
      return "assembling";
    case "done":
      return "done";
  }
}
