import { Fragment } from "react";

import { AGENT_LABEL, LOOP_ROLE_CLASS, LOOP_ROLE_LABEL } from "@/i18n/agent-labels";

import type { CellSlice, LoopTurn } from "./agentState";

function readableBody(body: Record<string, unknown> | undefined): string {
  if (!body) return "";
  const summary = typeof body.summary === "string" ? body.summary : "";
  const diff = typeof body.diff === "string" ? body.diff : "";
  const rationale = typeof body.rationale === "string" ? body.rationale : "";
  const reco = typeof body.recommendation === "string" ? body.recommendation : "";
  const main = summary || diff || rationale;
  if (main && reco) return `${main} 권장: ${reco}`;
  return main || reco;
}

function elapsedLabel(durationMs: number | undefined): string | null {
  if (durationMs == null) return null;
  return `+${(durationMs / 1000).toFixed(1)}s`;
}

function bubbleMeta(cell: CellSlice, turn: LoopTurn): string | null {
  if (turn.role === "act") {
    const count = cell.agents[turn.agent_id].subtasks.length;
    return count > 0 ? `RAG ${count}회` : null;
  }
  return elapsedLabel(cell.agents[turn.agent_id].duration_ms);
}

function VerifyBubble({ turn, meta }: { turn: LoopTurn; meta: string | null }) {
  const pass = turn.verdict === "pass";
  const flagText = turn.flags && turn.flags.length > 0 ? turn.flags.join(", ") : "지적 사항 없음";
  return (
    <div className="bubble">
      <div className="bubble-head">
        <span className={`loop-tag ${LOOP_ROLE_CLASS.verify}`}>{LOOP_ROLE_LABEL.verify}</span>
        <span className="bubble-name">{AGENT_LABEL.verifier.name}</span>
        <span className="bubble-role">rule engine</span>
        {meta && <span className="bubble-ts">{meta}</span>}
      </div>
      <div className="bubble-body">
        {flagText}
        <span className={`loop-verdict ${pass ? "pass" : "rw"}`}>
          {pass ? "통과" : "재작성 요청"}
        </span>
      </div>
    </div>
  );
}

function roleText(turn: LoopTurn): string {
  if (turn.role === "judge") return "초안";
  if (turn.role === "improve") return "재작성";
  return AGENT_LABEL[turn.agent_id].role;
}

function TurnRow({ cell, turn }: { cell: CellSlice; turn: LoopTurn }) {
  const meta = bubbleMeta(cell, turn);
  if (turn.role === "verify") {
    return (
      <div className="msg-row" data-testid="loop-turn-verify">
        <div className="avatar-wrap verifier">
          <div className="avatar">점</div>
        </div>
        <VerifyBubble turn={turn} meta={meta} />
      </div>
    );
  }
  const label = AGENT_LABEL[turn.agent_id];
  const roleClass =
    turn.role === "improve"
      ? LOOP_ROLE_CLASS.improve
      : turn.role === "judge"
        ? LOOP_ROLE_CLASS.judge
        : LOOP_ROLE_CLASS.act;
  const avatarClass = turn.agent_id === "judge" ? "judge" : turn.agent_id;
  const body = readableBody(turn.body);
  return (
    <div className="msg-row" data-testid={`loop-turn-${turn.role}`}>
      <div className={`avatar-wrap ${avatarClass}`}>
        <div className="avatar">
          {turn.agent_id === "a" ? "기" : turn.agent_id === "b" ? "사" : "종"}
        </div>
      </div>
      <div className="bubble">
        <div className="bubble-head">
          <span className={`loop-tag ${roleClass}`}>{LOOP_ROLE_LABEL[turn.role]}</span>
          <span className="bubble-name">{label.name}</span>
          <span className="bubble-role">{roleText(turn)}</span>
          {meta && <span className="bubble-ts">{meta}</span>}
        </div>
        <div className={`bubble-body${turn.agent_id === "judge" ? " judge" : ""}`}>
          {body || (
            <span className="typing-dots">
              <span />
              <span />
              <span />
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

export function LoopConversation({ cell }: { cell: CellSlice }) {
  return (
    <div data-testid="loop-conversation">
      {cell.loop_turns.map((turn, i) => (
        <Fragment key={i}>
          {turn.role === "improve" && (
            <div className="loop-improve-divider">
              <span className="ln" /> 개선 — 검증 지적을 반영해 다시 작성 <span className="ln" />
            </div>
          )}
          <TurnRow cell={cell} turn={turn} />
        </Fragment>
      ))}
    </div>
  );
}
