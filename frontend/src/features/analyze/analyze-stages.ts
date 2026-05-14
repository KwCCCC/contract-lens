import type { JobStage } from "./state";

export type AnalyzeStage =
  | "reading"
  | "extracting"
  | "classifying"
  | "retrieving"
  | "comparing"
  | "assembling";

export const ANALYZE_STAGE_ORDER: AnalyzeStage[] = [
  "reading",
  "extracting",
  "classifying",
  "retrieving",
  "comparing",
  "assembling",
];

export const ANALYZE_STAGE_LABEL: Record<AnalyzeStage, string> = {
  reading: "문서 읽기",
  extracting: "항목 추출 · 개인정보 보호",
  classifying: "조항 분류",
  retrieving: "근거 검색",
  comparing: "대조 분석",
  assembling: "리포트 작성",
};

/** 각 단계의 기술 배지 (어떤 Upstage/Solar 기술이 도는지 표기) */
export const ANALYZE_STAGE_TECH: Record<AnalyzeStage, string> = {
  reading: "Upstage Document Parse",
  extracting: "Upstage Information Extract",
  classifying: "Solar Pro 3",
  retrieving: "RAG · Chroma + BM25",
  comparing: "Solar Pro 3 · 4 에이전트",
  assembling: "Solar Pro 3",
};

export function toAnalyzeStage(stage: JobStage): AnalyzeStage | "done" {
  switch (stage) {
    case "queued":
    case "format_conversion":
    case "validate_post_conversion":
    case "parsing":
      return "reading";
    case "extracting":
      return "extracting";
    case "classifying":
      return "classifying";
    case "retrieving":
      return "retrieving";
    case "comparing":
      return "comparing";
    case "assembling":
      return "assembling";
    case "done":
      return "done";
  }
}

export type StageStatus = "done" | "active" | "pending";

export function stageStatus(
  row: AnalyzeStage,
  current: JobStage
): StageStatus {
  const cur = toAnalyzeStage(current);
  if (cur === "done") return "done";
  const rowIdx = ANALYZE_STAGE_ORDER.indexOf(row);
  const curIdx = ANALYZE_STAGE_ORDER.indexOf(cur as AnalyzeStage);
  if (rowIdx < curIdx) return "done";
  if (rowIdx === curIdx) return "active";
  return "pending";
}
