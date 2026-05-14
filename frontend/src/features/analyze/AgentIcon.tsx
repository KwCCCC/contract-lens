import type { ReactNode } from "react";

import type { AgentId } from "./agentState";

const PATHS: Record<AgentId, ReactNode> = {
  a: (
    <path
      d="M12 3v18M3 8h18M5 12l3 6 3-6M13 12l3 6 3-6"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  ),
  b: (
    <path
      d="M4 20V8M10 20V4M16 20v-9M22 20H2"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  ),
  judge: (
    <path
      d="M12 3v9M5 7l14 5M5 12l14 5M9 21h6M12 12v9"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  ),
  verifier: (
    <>
      <path
        d="M12 3l8 4v5c0 5-3.5 8-8 9-4.5-1-8-4-8-9V7l8-4z"
        fill="none"
        stroke="currentColor"
        strokeWidth={1.8}
        strokeLinejoin="round"
      />
      <path
        d="M8.5 12l2.5 2.5 4.5-5"
        fill="none"
        stroke="currentColor"
        strokeWidth={1.8}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </>
  ),
};

export function AgentIcon({ agentId, size = 18 }: { agentId: AgentId; size?: number }) {
  return (
    <svg
      data-testid={`agent-icon-${agentId}`}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      {PATHS[agentId]}
    </svg>
  );
}
