import { Check, Loader2 } from "lucide-react";

import { AgentIcon } from "./AgentIcon";
import type { AgentId, AgentSlice } from "./agentState";

const AGENT_LABEL: Record<AgentId, { name: string; role: string }> = {
  a:        { name: "Analyzer A", role: "법무 · 표준" },
  b:        { name: "Analyzer B", role: "실무 · 통계+판례" },
  judge:    { name: "Judge",      role: "종합 판단" },
  verifier: { name: "Verifier",   role: "법적 해석 검사" },
};

export function AgentBubble({ agentId, agent }: { agentId: AgentId; agent: AgentSlice }) {
  const { name, role } = AGENT_LABEL[agentId];
  const tsText = agent.duration_ms !== undefined
    ? `+${(agent.duration_ms / 1000).toFixed(1)}s`
    : "...";
  const showSubtrail = agent.subtasks.length > 0;
  const isActive = agent.status === "running";

  return (
    <div
      data-testid={`agent-bubble-${agentId}`}
      data-status={agent.status}
      className="msg-row"
    >
      <div className={`avatar-wrap ${agentId}${isActive ? " active" : ""}`}>
        <div className="avatar-halo ring1" />
        <div className="avatar-halo ring2" />
        <div className="avatar">
          <AgentIcon agentId={agentId} />
        </div>
      </div>
      <div className="bubble">
        <div className="bubble-head">
          <span className="bubble-name">{name}</span>
          <span className="bubble-role">{role}</span>
          <span className="bubble-ts">{tsText}</span>
        </div>
        {showSubtrail && (
          <ul className="subtrail">
            {agent.subtasks.map((s) => (
              <li key={s.id} className={s.status === "running" ? "running" : ""}>
                <span className={`ico ${s.status === "done" ? "ico-done" : "ico-run"}`}>
                  {s.status === "done"
                    ? <Check size={10} strokeWidth={3} />
                    : <Loader2 size={14} className="animate-spin" />}
                </span>
                <span className="sub-label">{s.label}</span>
                {s.status === "done" && s.duration_ms !== undefined && (
                  <span className="miniprog"><strong>{s.duration_ms}ms</strong></span>
                )}
                {s.status === "running" && s.current !== undefined && s.total !== undefined && (
                  <span className="miniprog"><strong>{s.current}</strong> / {s.total}</span>
                )}
              </li>
            ))}
          </ul>
        )}
        {agent.status === "done" && agent.message ? (
          <div
            data-testid={`agent-bubble-body-${agentId}`}
            className={`bubble-body${agentId === "judge" ? " judge" : ""}`}
          >
            <MessageBody body={agent.message} />
          </div>
        ) : agent.status === "running" ? (
          <div className="bubble-body">
            <span className="typing-dots"><span /><span /><span /></span>
          </div>
        ) : agent.status === "done" ? (
          <div
            data-testid={`agent-bubble-placeholder-${agentId}`}
            className="bubble-body placeholder"
          >
            <Loader2 size={12} className="animate-spin" /> 결과 정리 중...
          </div>
        ) : null}
        {agent.status === "done" && agent.message && (
          <span
            data-testid={`agent-bubble-check-${agentId}`}
            className="bubble-check"
          >
            <Check size={10} strokeWidth={3} /> 완료
          </span>
        )}
      </div>
    </div>
  );
}

function MessageBody({ body }: { body: Record<string, unknown> }) {
  const summary = typeof body.summary === "string" ? body.summary : null;
  const reco = typeof body.recommendation === "string" ? body.recommendation : null;
  if (!summary && !reco) {
    return <pre style={{ fontSize: "11px", whiteSpace: "pre-wrap" }}>{JSON.stringify(body, null, 2)}</pre>;
  }
  return (
    <>
      {summary && <div>{summary}</div>}
      {reco && <div style={{ marginTop: 6, fontSize: "12px", opacity: 0.9 }}>권장: {reco}</div>}
    </>
  );
}
