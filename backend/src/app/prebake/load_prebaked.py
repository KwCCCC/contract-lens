"""prebaked sample report 를 DB 에 적재한다 (배포 startup).

`sample_cli --no-mock` 이 생성·커밋한 `seed/prebaked_reports.json` 을 reports
테이블에, `samples.yaml` 을 samples 테이블에 idempotent upsert 한다.
entrypoint.sh 가 `alembic upgrade head` 직후 호출 — 재배포마다 커밋된 seed 가
prod DB 에 자동 반영된다.

usage:
  python -m app.prebake.load_prebaked
"""
from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from sqlmodel import Session

from app.db import engine, init_db
from app.models.sample import Sample
from app.prebake.sample_cli import (
    BACKEND_DIR,
    PREBAKED_REPORTS_PATH,
    _load_samples_yaml,
    _seed_samples_table,
    _upsert_report,
)


def load_prebaked_reports(
    session: Session, path: Path = PREBAKED_REPORTS_PATH
) -> int:
    """seed JSON 의 report row 를 reports 테이블에 upsert. 파일 없으면 0."""
    if not path.exists():
        return 0
    rows = json.loads(path.read_text(encoding="utf-8"))
    count = 0
    for row in rows:
        _upsert_report(session, str(row["id"]), str(row["clean_report"]))
        count += 1
    return count


def load_prebaked_sse_paths(
    session_factory: Callable[[], Session], *, seed_dir: Path | None = None
) -> int:
    """seed_dir 내 *.json 파일을 스캔하여 Sample.sse_recording_path 를 갱신.

    Returns:
        업데이트된 row 수.
    """
    seed_dir = seed_dir or (BACKEND_DIR / "seed" / "prebaked_sse")
    if not seed_dir.exists():
        return 0
    n = 0
    with session_factory() as session:
        for jf in sorted(seed_dir.glob("*.json")):
            sample_id = jf.stem
            row = session.get(Sample, sample_id)
            if row is None:
                continue
            row.sse_recording_path = jf.name  # 파일명만 — 절대경로 금지 (Railway 이식성)
            session.add(row)
            n += 1
        session.commit()
    return n


def main() -> int:
    init_db()

    def _session_factory() -> Session:
        return Session(engine)

    with Session(engine) as session:
        # reports 먼저 (samples.prebaked_report_id FK 제약 충족)
        n_reports = load_prebaked_reports(session)
        n_samples = _seed_samples_table(session, _load_samples_yaml())
    n_sse = load_prebaked_sse_paths(_session_factory)
    print(f"OK prebaked reports={n_reports} samples={n_samples} sse={n_sse}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
