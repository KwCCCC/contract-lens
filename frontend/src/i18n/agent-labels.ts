import type { AgentId, LoopRole } from "@/features/analyze/agentState";

export const AGENT_LABEL: Record<AgentId, { name: string; role: string }> = {
  a: { name: "기준 검토 에이전트", role: "표준계약서 대조" },
  b: { name: "사례 검토 에이전트", role: "판례·업종 통계" },
  judge: { name: "종합 검토 에이전트", role: "결론 정리" },
  verifier: { name: "분석 내용 검증 에이전트", role: "법률 표현 검사" },
};

export const LOOP_ROLE_LABEL: Record<LoopRole, string> = {
  act: "행동",
  judge: "판단",
  verify: "검증",
  improve: "개선",
};

export const LOOP_ROLE_CLASS: Record<LoopRole, string> = {
  act: "loop-tag-act",
  judge: "loop-tag-judge",
  verify: "loop-tag-verify",
  improve: "loop-tag-improve",
};
