import type { AgentId, AgentSlice, CellSlice } from "./agentState";

const AGENT_ORDER: AgentId[] = ["a", "b", "judge", "verifier"];

export interface SplitCells {
  done: CellSlice[];
  inflight: CellSlice[];
  queued: CellSlice[];
}

/** 에이전트 중 하나라도 pending 이 아니면 실제 검토 진행 중(inflight) */
function isInflight(cell: CellSlice): boolean {
  return AGENT_ORDER.some((id) => cell.agents[id].status !== "pending");
}

export function splitCells(cells: CellSlice[]): SplitCells {
  const done: CellSlice[] = [];
  const inflight: CellSlice[] = [];
  const queued: CellSlice[] = [];
  for (const c of cells) {
    if (c.status === "done") done.push(c);
    else if (isInflight(c)) inflight.push(c);
    else queued.push(c);
  }
  return { done, inflight, queued };
}

/** agent_message.body 에서 사람이 읽을 텍스트만. 알 수 없으면 빈 문자열 (raw JSON 금지) */
export function readableAgentText(body: Record<string, unknown> | undefined): string {
  if (!body) return "";
  const summary = typeof body.summary === "string" ? body.summary : "";
  const diff = typeof body.diff === "string" ? body.diff : "";
  const rationale = typeof body.rationale === "string" ? body.rationale : "";
  const reco = typeof body.recommendation === "string" ? body.recommendation : "";
  const main = summary || diff || rationale;
  if (main && reco) return `${main} 권장: ${reco}`;
  return main || reco;
}

/** 완료 조항의 판정 라벨 */
export function doneCellVerdictLabel(cell: CellSlice): string {
  const lastVerify = [...cell.loop_turns].reverse().find((t) => t.role === "verify");
  const passed = lastVerify?.verdict === "pass";
  if (!passed) return "검토 실패";
  if (cell.rewrite_attempts > 0) return `재작성 ${cell.rewrite_attempts}회 → 통과`;
  return "통과";
}

/** 에이전트 슬라이스의 표시용 텍스트 */
export function agentDisplayText(slice: AgentSlice): string {
  return readableAgentText(slice.message);
}

export { AGENT_ORDER };
