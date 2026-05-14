import type { CellSlice } from "./agentState";

interface Props {
  cells: CellSlice[];
  selectedId: string | null;
  onSelect: (cellId: string) => void;
}

export function ClauseList({ cells, selectedId, onSelect }: Props) {
  return (
    <div className="md-list" data-testid="clause-list">
      <div className="md-list-l">
        조항 {cells.filter((c) => c.status === "done").length}/{cells.length}
      </div>
      {cells.map((c) => (
        <button
          key={c.cell_id}
          type="button"
          data-testid={`clause-row-${c.cell_id}`}
          className={`md-li ${c.status}${c.cell_id === selectedId ? " sel" : ""}`}
          aria-current={c.cell_id === selectedId ? "true" : undefined}
          onClick={() => onSelect(c.cell_id)}
        >
          <span>
            <span className="dot" /> {c.title}
          </span>
          {c.rewrite_attempts > 0 && <span className="flag">!</span>}
        </button>
      ))}
    </div>
  );
}
