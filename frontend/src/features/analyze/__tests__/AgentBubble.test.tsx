import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";

import { AgentBubble } from "../AgentBubble";
import { emptyAgentSlice } from "../agentState";
import { analyzeReducer, type AnalyzeState } from "../state";

const baseAgents = emptyAgentSlice();

describe("AgentBubble", () => {
  test("pending agent — bubble 미렌더 또는 head 만 노출", () => {
    render(<AgentBubble agentId="a" agent={baseAgents.a} />);
    expect(screen.getByTestId("agent-bubble-a")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-a")).toHaveAttribute("data-status", "pending");
    expect(screen.queryByTestId("agent-bubble-body-a")).toBeNull();
  });

  test("running agent — subtrail + typing-dots 노출, check badge 없음", () => {
    const agent = {
      ...baseAgents.a,
      status: "running" as const,
      started_at: 1,
      subtasks: [
        { id: "search", label: "표준 인용 검색", status: "running" as const },
      ],
    };
    const { container } = render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-a")).toHaveAttribute("data-status", "running");
    expect(screen.getByText("표준 인용 검색")).toBeInTheDocument();
    expect(container.querySelector(".typing-dots")).toBeTruthy();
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

  test("status=failed → data-status=failed", () => {
    const agent = {
      ...baseAgents.a,
      status: "failed" as const,
      duration_ms: 1000,
      subtasks: [],
    };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-a")).toHaveAttribute("data-status", "failed");
  });

  test("avatar-wrap 에 ring1/ring2 halo 노출 (running active 시)", () => {
    const agent = { ...baseAgents.a, status: "running" as const, started_at: 1, subtasks: [] };
    const { container } = render(<AgentBubble agentId="a" agent={agent} />);
    const wrap = container.querySelector(".avatar-wrap");
    expect(wrap?.className).toContain("active");
    expect(wrap?.querySelector(".avatar-halo.ring1")).toBeTruthy();
    expect(wrap?.querySelector(".avatar-halo.ring2")).toBeTruthy();
  });

  test("AgentIcon SVG 가 avatar 안 렌더", () => {
    render(<AgentBubble agentId="judge" agent={{ ...baseAgents.judge, status: "pending" }} />);
    expect(screen.getByTestId("agent-icon-judge")).toBeInTheDocument();
  });

  test("subtrail running 행에 current/total miniprog 노출 (U-5 폐기)", () => {
    const agent = {
      ...baseAgents.verifier,
      status: "running" as const,
      subtasks: [{ id: "scan", label: "비교 사실 외 단정 표현 스캔", status: "running" as const, current: 3, total: 5 }],
    };
    render(<AgentBubble agentId="verifier" agent={agent} />);
    expect(screen.getByText("3")).toBeInTheDocument();
    expect(screen.getByText(/\/ 5/)).toBeInTheDocument();
  });

  test("judge done body 가 .bubble-body.judge 클래스 (어두운 배경)", () => {
    const agent = { ...baseAgents.judge, status: "done" as const, duration_ms: 5000, message: { summary: "차이 있음" } };
    const { container } = render(<AgentBubble agentId="judge" agent={agent} />);
    const body = container.querySelector('[data-testid="agent-bubble-body-judge"]');
    expect(body?.className).toContain("judge");
  });

  test("running 상태 + message 없음 → typing-dots 노출", () => {
    const agent = { ...baseAgents.a, status: "running" as const, started_at: 1, subtasks: [] };
    const { container } = render(<AgentBubble agentId="a" agent={agent} />);
    expect(container.querySelector(".typing-dots")).toBeTruthy();
  });

  test("done + message 없음 → placeholder '결과 정리 중'", () => {
    const agent = { ...baseAgents.a, status: "done" as const, duration_ms: 1000 };
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-placeholder-a").textContent).toContain("결과 정리 중");
  });

  test("pending 상태에서 subtrail/body/check 미렌더, bubble-head 만 노출", () => {
    const { container } = render(<AgentBubble agentId="a" agent={baseAgents.a} />);
    expect(container.querySelector(".subtrail")).toBeNull();
    expect(container.querySelector(".bubble-body")).toBeNull();
    expect(container.querySelector(".bubble-check")).toBeNull();
    expect(container.querySelector(".bubble-head")).toBeTruthy();
  });

  test("ts: duration_ms undefined 시 '...'", () => {
    render(<AgentBubble agentId="a" agent={{ ...baseAgents.a, status: "running", started_at: 1 }} />);
    expect(screen.getByText("...")).toBeInTheDocument();
  });

  test("ts: duration_ms 있을 때 '+X.Xs' 표기", () => {
    render(<AgentBubble agentId="a" agent={{ ...baseAgents.a, status: "done", duration_ms: 4200 }} />);
    expect(screen.getByText("+4.2s")).toBeInTheDocument();
  });

  test("AGENT_LABEL role 텍스트가 middle dot (·) 사용", () => {
    const { container } = render(<AgentBubble agentId="a" agent={baseAgents.a} />);
    const role = container.querySelector(".bubble-role");
    expect(role?.textContent).toBe("법무 · 표준");
  });
});

describe("AgentBubble race — reducer 통합", () => {
  function makeState(): AnalyzeState {
    let s: AnalyzeState = {
      status: "streaming",
      jobId: "j",
      stage: "comparing",
      stageLabel: "comparing",
      progress: [],
      itemsDone: 0,
      itemsTotal: 5,
      isCatchUpPending: false,
      cells: [],
      active_cell_index: null,
      prep_started_at: 0,
      prep_ended_at: 0,
      prep_duration_ms: 0,
    };
    s = analyzeReducer(s, { type: "CELL_STARTED", cell_id: "c1", cell_index: 0, title: "t", clause_ref: "r" });
    s = analyzeReducer(s, { type: "AGENT_STARTED", cell_id: "c1", agent_id: "a", started_at: 0 });
    return s;
  }

  test("AGENT_DONE 이 AGENT_MESSAGE 보다 먼저 도착해도 빈 bubble 미렌더", () => {
    let s = makeState();
    s = analyzeReducer(s, { type: "AGENT_DONE", cell_id: "c1", agent_id: "a", duration_ms: 5000, status: "ok" });
    if (s.status !== "streaming") throw new Error();
    const agent = s.cells[0]!.agents.a;
    expect(agent.status).toBe("done");
    expect(agent.message).toBeUndefined();

    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.queryByTestId("agent-bubble-body-a")).toBeNull();
    expect(screen.queryByTestId("agent-bubble-check-a")).toBeNull();
    expect(screen.getByTestId("agent-bubble-placeholder-a")).toHaveTextContent("결과 정리 중");
  });

  test("AGENT_MESSAGE 가 뒤늦게 도착하면 body + check 정상 노출", () => {
    let s = makeState();
    s = analyzeReducer(s, { type: "AGENT_DONE", cell_id: "c1", agent_id: "a", duration_ms: 5000, status: "ok" });
    s = analyzeReducer(s, { type: "AGENT_MESSAGE", cell_id: "c1", agent_id: "a", body: { summary: "차이 있음" }, ts: 1 });
    if (s.status !== "streaming") throw new Error();
    const agent = s.cells[0]!.agents.a;
    render(<AgentBubble agentId="a" agent={agent} />);
    expect(screen.getByTestId("agent-bubble-body-a")).toBeInTheDocument();
    expect(screen.getByTestId("agent-bubble-check-a")).toBeInTheDocument();
    expect(screen.getByText(/차이 있음/)).toBeInTheDocument();
  });
});
