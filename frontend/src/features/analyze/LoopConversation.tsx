import { Fragment } from "react";

import { AGENT_LABEL, LOOP_ROLE_CLASS, LOOP_ROLE_LABEL } from "@/i18n/agent-labels";

import type { LoopTurn } from "./agentState";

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

function VerifyBubble({ turn }: { turn: LoopTurn }) {
  const pass = turn.verdict === "pass";
  const flagText = turn.flags && turn.flags.length > 0 ? turn.flags.join(", ") : "지적 사항 없음";
  return (
    <div className="bubble">
      <div className="bubble-head">
        <span className={`loop-tag ${LOOP_ROLE_CLASS.verify}`}>{LOOP_ROLE_LABEL.verify}</span>
        <span className="bubble-name">{AGENT_LABEL.verifier.name}</span>
        <span className="bubble-role">{AGENT_LABEL.verifier.role}</span>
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

function TurnRow({ turn }: { turn: LoopTurn }) {
  if (turn.role === "verify") {
    return (
      <div className="msg-row" data-testid="loop-turn-verify">
        <div className="avatar-wrap verifier">
          <div className="avatar">점</div>
        </div>
        <VerifyBubble turn={turn} />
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
  const roleLabel = LOOP_ROLE_LABEL[turn.role];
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
          <span className={`loop-tag ${roleClass}`}>{roleLabel}</span>
          <span className="bubble-name">{label.name}</span>
          <span className="bubble-role">{label.role}</span>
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

export function LoopConversation({ turns }: { turns: LoopTurn[] }) {
  return (
    <div data-testid="loop-conversation">
      {turns.map((turn, i) => (
        <Fragment key={i}>
          {turn.role === "improve" && (
            <div className="loop-improve-divider">
              <span className="ln" /> 개선 — 검증 지적을 반영해 다시 작성 <span className="ln" />
            </div>
          )}
          <TurnRow turn={turn} />
        </Fragment>
      ))}
    </div>
  );
}
