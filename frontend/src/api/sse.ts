import type { SseSchema as SseEvent } from "./events";
import { ProblemError, type ProblemDetails } from "./problem";

type SseEventName =
  | "stage"
  | "progress"
  | "done"
  | "error"
  | "cancelled"
  | "agent_started"
  | "agent_subtask_started"
  | "agent_subtask_progress"
  | "agent_subtask_done"
  | "agent_message"
  | "agent_done";

const TERMINAL_EVENTS: ReadonlySet<SseEventName> = new Set([
  "done",
  "cancelled",
  "error",
] as const);

function malformed(): ProblemError {
  return new ProblemError({
    type: "about:blank",
    title: "SSE 응답 형식 오류",
    status: 502,
    code: "sse_malformed",
  } as ProblemDetails);
}

function networkError(): ProblemError {
  return new ProblemError({
    type: "about:blank",
    title: "서버와의 연결이 끊어졌습니다",
    status: 503,
    code: "network_error",
  } as ProblemDetails);
}

export function openSseStream(
  jobId: string,
  onEvent: (e: SseEvent) => void,
  onProblem: (p: ProblemError) => void,
): () => void {
  const base =
    (import.meta.env.VITE_API_BASE as string | undefined) ?? "http://localhost:8000";
  const url = `${base}/api/v1/jobs/${jobId}/events`;
  const es = new EventSource(url, { withCredentials: false });

  let receivedTerminal = false;
  let manuallyClosed = false;

  const handle = (name: SseEventName) => (msg: MessageEvent) => {
    let parsed: SseEvent;
    try {
      parsed = JSON.parse(msg.data as string) as SseEvent;
    } catch {
      onProblem(malformed());
      return;
    }
    if (TERMINAL_EVENTS.has(name)) receivedTerminal = true;
    onEvent(parsed);
  };

  const names: readonly SseEventName[] = [
    "stage",
    "progress",
    "done",
    "error",
    "cancelled",
    "agent_started",
    "agent_subtask_started",
    "agent_subtask_progress",
    "agent_subtask_done",
    "agent_message",
    "agent_done",
  ];
  for (const name of names) {
    es.addEventListener(name, handle(name) as EventListener);
  }

  es.onerror = () => {
    if (es.readyState !== EventSource.CLOSED) return;
    if (manuallyClosed || receivedTerminal) return;
    onProblem(networkError());
  };

  return () => {
    manuallyClosed = true;
    es.close();
  };
}
