import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { AgentBubble } from "../AgentBubble";
import { emptyAgentSlice } from "../agentState";

const baseAgents = emptyAgentSlice();

describe("AgentBubble", () => {
  test("pending agent — bubble 미렌더 또는 head 만 노출", () => {
    render(<AgentBubble agentId="a" agent={baseAgents.a} />);
    expect(screen.getByTestId("agent-bubble-a")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-a")).toHaveAttribute("data-status", "pending");
    expect(screen.queryByTestId("agent-bubble-body-a")).toBeNull();
  });

  test("running agent — subtrail + placeholder body 노출, check badge 없음", () => {
    const agent = {
      ...baseAgents.a,
      status: "running" as const,
      started_at: 1,
      subtasks: [
        { id: "search", label: "표준 인용 검색", status: "running" as const },
      ],
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-a")).toHaveAttribute("data-status", "running");
    expect(screen.getByText("표준 인용 검색")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-placeholder-a")).toBeInTheDocument();
    expect(screen.queryByTestId("agent-bubble-check-a")).toBeNull();
  });

  test("subtrail done 행은 duration_ms 노출", () => {
    const agent = {
      ...baseAgents.a,
      status: "running" as const,
      subtasks: [
        { id: "search", label: "검색", status: "done" as const, duration_ms: 420 },
        { id: "match", label: "매칭", status: "running" as const },
      ],
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByText("420ms")).toBeInTheDocument();
  });

  test("body-gate: status=done + message 없음 → placeholder 노출, check 없음", () => {
    const agent = {
      ...baseAgents.a,
      status: "done" as const,
      duration_ms: 5000,
      subtasks: [],
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-placeholder-a")).toBeInTheDocument();
    expect(screen.queryByTestId("agent-bubble-check-a")).toBeNull();
    expect(screen.queryByTestId("agent-bubble-body-a")).toBeNull();
  });

  test("body-gate: status=done + message 있음 → body + check 노출", () => {
    const agent = {
      ...baseAgents.a,
      status: "done" as const,
      duration_ms: 5000,
      subtasks: [],
      message: { summary: "차이 있음", recommendation: "재협상" },
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-body-a")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-check-a")).toBeInTheDocument();
    expect(screen.getByText(/차이 있음/)).toBeInTheDocument();
  });

  test("status=failed → 빨간 X badge + 에러 placeholder", () => {
    const agent = {
      ...baseAgents.a,
      status: "failed" as const,
      duration_ms: 1000,
      subtasks: [],
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-a")).toHaveAttribute("data-status", "failed");
  });
});
