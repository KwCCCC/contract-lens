import { Check, Loader2 } from "lucide-react";

import type { AgentId, AgentSlice } from "./agentState";

const AGENT_LABEL: Record<AgentId, { name: string; role: string }> = {
  a:        { name: "Analyzer A", role: "법무 × 표준" },
  b:        { name: "Analyzer B", role: "실무 × 통계+판례" },
  judge:    { name: "Judge",      role: "종합 판단" },
  verifier: { name: "Verifier",   role: "법적 해석 검사" },
};

export function AgentBubble({ agentId, agent }: { agentId: AgentId; agent: AgentSlice }) {
  const { name, role } = AGENT_LABEL[agentId];
  const showBody = agent.status === "done" && !!agent.message;
  const showSubtrail = agent.subtasks.length > 0;
  return (
    <div
      data-testid={`agent-bubble-${agentId}`}
      data-status={agent.status}
      className="grid grid-cols-[56px_1fr] gap-3.5 mb-3"
    >
      <Avatar agentId={agentId} status={agent.status} />
      <div className="bg-white border border-slate-200 rounded-xl p-3.5">
        <div className="flex items-baseline gap-2 mb-2">
          <span className="text-[13px] font-bold text-slate-900">{name}</span>
          <span className="text-[11px] text-slate-500 px-1.5 py-0.5 bg-slate-100 rounded">{role}</span>
          {agent.duration_ms !== undefined && (
            <span className="ml-auto text-[11px] text-slate-400 tabular-nums">
              {(agent.duration_ms / 1000).toFixed(1)}s
            </span>
          )}
        </div>
        {showSubtrail && (
          <ul className="bg-slate-50 border border-dashed border-slate-200 rounded-lg px-3 py-2 mb-2.5 text-[11.5px] space-y-1">
            {agent.subtasks.map((s) => (
              <li key={s.id} className={`flex items-center gap-2 ${s.status === "running" ? "text-slate-900 font-semibold" : "text-slate-600"}`}>
                {s.status === "done" ? (
                  <span className="w-3.5 h-3.5 bg-emerald-600 rounded-full grid place-items-center flex-none">
                    <Check className="w-2 h-2 text-white" strokeWidth={3} />
                  </span>
                ) : (
                  <Loader2 className="w-3.5 h-3.5 text-blue-500 animate-spin flex-none" />
                )}
                <span className="flex-1">{s.label}</span>
                {s.status === "done" && s.duration_ms !== undefined && (
                  <span className="text-slate-500 tabular-nums">{s.duration_ms}ms</span>
                )}
              </li>
            ))}
          </ul>
        )}
        {showBody ? (
          <div
            data-testid={`agent-bubble-body-${agentId}`}
            className={`text-[12.5px] leading-relaxed ${agentId === "judge" ? "bg-slate-900 text-white p-2 rounded-md" : "text-slate-700"}`}
          >
            <MessageBody body={agent.message!} />
          </div>
        ) : agent.status !== "pending" ? (
          <div
            data-testid={`agent-bubble-placeholder-${agentId}`}
            className="text-[12px] text-slate-500 flex items-center gap-2"
          >
            <Loader2 className="w-3 h-3 animate-spin" />
            {agent.status === "done" ? "결과 정리 중..." : "분석 중..."}
          </div>
        ) : null}
        {showBody && (
          <span
            data-testid={`agent-bubble-check-${agentId}`}
            className="inline-flex items-center gap-1 mt-1 text-[10.5px] text-emerald-700 font-semibold"
          >
            <Check className="w-3 h-3" strokeWidth={3} /> 완료
          </span>
        )}
      </div>
    </div>
  );
}

function Avatar({ agentId, status }: { agentId: AgentId; status: AgentSlice["status"] }) {
  const letter = agentId === "judge" ? "J" : agentId === "verifier" ? "V" : agentId.toUpperCase();
  return (
    <div className={`relative w-12 h-12 grid place-items-center ${status === "running" ? "agent-avatar-active" : ""}`}>
      <div className="w-9 h-9 rounded-full bg-slate-900 text-white grid place-items-center text-[12px] font-bold z-10">
        {letter}
      </div>
    </div>
  );
}

function MessageBody({ body }: { body: Record<string, unknown> }) {
  const summary = typeof body.summary === "string" ? body.summary : null;
  const reco = typeof body.recommendation === "string" ? body.recommendation : null;
  if (!summary && !reco) {
    return <pre className="text-[11px] whitespace-pre-wrap">{JSON.stringify(body, null, 2)}</pre>;
  }
  return (
    <>
      {summary && <div>{summary}</div>}
      {reco && <div className="mt-1.5 text-[12px] opacity-90">권장: {reco}</div>}
    </>
  );
}
