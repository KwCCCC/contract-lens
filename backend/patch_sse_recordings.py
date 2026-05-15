"""캡처된 SSE 녹화에 progress(cell_started/done) 이벤트를 합성하여 patch.

운영 흐름 모사:
- comparing stage 진입 시점에 sentinel progress (items_total=N, items_done=0) 1개 발행 → 0/N 시작
- 각 cell 의 첫 agent_started 직전: progress running (items_done=None) → CELL_STARTED 트리거
- 각 cell 의 마지막 agent 직후: progress done (items_done=누적, items_total=N) → CELL_DONE + 카운트 증가
- 누적 카운트는 ts 정렬 후 재할당 (cell 끝나는 순서 기준)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from sqlmodel import Session

from app.db import engine
from app.models.report import Report
from app.models.sample import Sample

SEED_DIR = Path("seed/prebaked_sse")
CELL_ID_RE = re.compile(r"^c-\d+-(\d+)$")


def patch_one(sample_path: Path) -> None:
    sid = sample_path.stem
    with Session(engine) as s:
        sample = s.get(Sample, sid)
        if sample is None or sample.prebaked_report_id is None:
            print(f"SKIP {sid}")
            return
        report = s.get(Report, sample.prebaked_report_id)
        if report is None:
            print(f"SKIP {sid}: no report")
            return
    clean = json.loads(report.clean_report)
    by_order = {c.get("clause_order"): c for c in clean.get("clauses", [])}

    data = json.loads(sample_path.read_text())
    events = data["events"]
    # 기존 progress 제거
    events = [e for e in events if e["type"] != "progress"]
    seqs = [e["payload"].get("seq", 0) for e in events if isinstance(e["payload"].get("seq"), int)]
    next_seq = (max(seqs) + 1) if seqs else 1
    duration_ms = data["duration_ms"]

    # cell appearance 순서와 ts 수집
    first_ts: dict[str, int] = {}
    last_ts: dict[str, int] = {}
    cell_order: list[str] = []
    comparing_ts: int | None = None
    for ev in events:
        if ev["type"] == "stage" and ev["payload"].get("stage") == "comparing" and comparing_ts is None:
            comparing_ts = ev["ts_ms"]
        cell_id = ev["payload"].get("cell_id")
        if not cell_id or not CELL_ID_RE.match(cell_id):
            continue
        ts = ev["ts_ms"]
        if cell_id not in first_ts:
            first_ts[cell_id] = ts
            cell_order.append(cell_id)
        last_ts[cell_id] = ts

    total = len(cell_order)
    if total == 0:
        sample_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"SKIP {sid}: no cell found")
        return

    synth: list[dict] = []

    # sentinel: comparing 진입 시점 (또는 첫 cell 직전) 에 0/N
    sentinel_ts = comparing_ts if comparing_ts is not None else max(0, min(first_ts.values()) - 100)
    synth.append({
        "ts_ms": sentinel_ts,
        "type": "progress",
        "payload": {
            "seq": next_seq,
            "stage": "comparing",
            "item_id": None,
            "item_label": None,
            "item_status": None,
            "item_substep": None,
            "items_done": 0,
            "items_total": total,
        },
    })
    next_seq += 1

    # cell 별 running (items_done=None) + done (items_done 은 후처리에서 재할당)
    for cell_id in cell_order:
        m = CELL_ID_RE.match(cell_id)
        clause = by_order.get(int(m.group(1))) if m else None
        source_text = (clause.get("source_text", "") if clause else "") or ""
        order = clause.get("clause_order") if clause else None

        synth.append({
            "ts_ms": max(sentinel_ts + 1, first_ts[cell_id] - 1),
            "type": "progress",
            "payload": {
                "seq": next_seq,
                "stage": "comparing",
                "item_id": cell_id,
                "item_label": source_text[:40] if source_text else (f"제{order}조" if order else cell_id),
                "item_status": "running",
                "item_substep": f"§{order}" if order is not None else None,
                "items_done": None,
                "items_total": total,
            },
        })
        next_seq += 1
        synth.append({
            "ts_ms": min(duration_ms, last_ts[cell_id] + 1),
            "type": "progress",
            "payload": {
                "seq": next_seq,
                "stage": "comparing",
                "item_id": cell_id,
                "item_label": None,
                "item_status": "done",
                "item_substep": None,
                "items_done": 0,  # 후처리에서 재할당
                "items_total": total,
            },
        })
        next_seq += 1

    out = events + synth

    def _key(e: dict) -> tuple[int, int]:
        if e["type"] == "progress" and e["payload"].get("item_status") is None and e["payload"].get("item_id") is None:
            return (e["ts_ms"], -1)  # sentinel 가장 먼저
        if e["type"] == "progress" and e["payload"].get("item_status") == "running":
            return (e["ts_ms"], 0)
        if e["type"] == "done":
            return (e["ts_ms"], 9)
        if e["type"] == "progress" and e["payload"].get("item_status") == "done":
            return (e["ts_ms"], 2)
        return (e["ts_ms"], 1)

    out.sort(key=_key)

    # progress done 의 items_done 을 정렬 순서대로 1..total 재할당
    done_counter = 0
    for ev in out:
        if ev["type"] == "progress" and ev["payload"].get("item_status") == "done":
            done_counter += 1
            ev["payload"]["items_done"] = done_counter

    data["events"] = out
    sample_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK {sid}: cells={total} events {len(events)} -> {len(out)}")


def main() -> None:
    for p in sorted(SEED_DIR.glob("*.json")):
        patch_one(p)


if __name__ == "__main__":
    main()
