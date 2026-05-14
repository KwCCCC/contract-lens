export type AgentId = "a" | "b" | "judge" | "verifier";

export interface Subtask {
  id: string;
  label: string;
  status: "running" | "done";
  current?: number;
  total?: number;
  duration_ms?: number;
}

export interface AgentSlice {
  status: "pending" | "running" | "done" | "failed";
  started_at?: number;
  ended_at?: number;
  duration_ms?: number;
  subtasks: Subtask[];
  message?: Record<string, unknown>;
}

export interface CellSlice {
  cell_id: string;
  cell_index: number;
  title: string;
  clause_ref: string;
  status: "pending" | "running" | "done";
  agents: Record<AgentId, AgentSlice>;
}

export function emptyAgentSlice(): Record<AgentId, AgentSlice> {
  const blank: AgentSlice = { status: "pending", subtasks: [] };
  return { a: { ...blank }, b: { ...blank }, judge: { ...blank }, verifier: { ...blank } };
}

function findIndex(cells: CellSlice[], cell_id: string): number {
  for (let i = 0; i < cells.length; i++) if (cells[i]!.cell_id === cell_id) return i;
  return -1;
}

function updateCell(cells: CellSlice[], cell_id: string, mutator: (c: CellSlice) => CellSlice): CellSlice[] {
  const idx = findIndex(cells, cell_id);
  if (idx === -1) return cells;
  const next = cells.slice();
  next[idx] = mutator(cells[idx]!);
  return next;
}

function updateAgent(cell: CellSlice, agent_id: AgentId, mutator: (a: AgentSlice) => AgentSlice): CellSlice {
  return { ...cell, agents: { ...cell.agents, [agent_id]: mutator(cell.agents[agent_id]) } };
}

export function applyCellStarted(
  cells: CellSlice[],
  e: { cell_id: string; cell_index: number; title: string; clause_ref: string },
): CellSlice[] {
  if (findIndex(cells, e.cell_id) !== -1) return cells;
  return [
    ...cells,
    {
      cell_id: e.cell_id,
      cell_index: e.cell_index,
      title: e.title,
      clause_ref: e.clause_ref,
      status: "running",
      agents: emptyAgentSlice(),
    },
  ];
}

export function applyCellDone(cells: CellSlice[], e: { cell_id: string }): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) => ({ ...c, status: "done" }));
}

export function applyAgentStarted(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; started_at: number },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({ ...a, status: "running", started_at: e.started_at })),
  );
}

export function applyAgentSubtaskStarted(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; subtask_id: string; label: string },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({
      ...a,
      subtasks: [
        ...a.subtasks,
        { id: e.subtask_id, label: e.label, status: "running" },
      ],
    })),
  );
}

export function applyAgentSubtaskDone(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; subtask_id: string; duration_ms: number },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({
      ...a,
      subtasks: a.subtasks.map((s) =>
        s.id === e.subtask_id ? { ...s, status: "done", duration_ms: e.duration_ms } : s,
      ),
    })),
  );
}

export function applyAgentSubtaskProgress(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; subtask_id: string; current: number; total: number },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({
      ...a,
      subtasks: a.subtasks.map((s) =>
        s.id === e.subtask_id ? { ...s, current: e.current, total: e.total } : s,
      ),
    })),
  );
}

export function applyAgentMessage(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; body: Record<string, unknown>; ts: number },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({ ...a, message: e.body })),
  );
}

export function applyAgentDone(
  cells: CellSlice[],
  e: { cell_id: string; agent_id: AgentId; duration_ms: number; status: "ok" | "failed" },
): CellSlice[] {
  return updateCell(cells, e.cell_id, (c) =>
    updateAgent(c, e.agent_id, (a) => ({
      ...a,
      status: e.status === "failed" ? "failed" : "done",
      duration_ms: e.duration_ms,
    })),
  );
}
