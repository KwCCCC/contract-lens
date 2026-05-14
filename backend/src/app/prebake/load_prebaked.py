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
from pathlib import Path

from sqlmodel import Session

from app.db import engine, init_db
from app.prebake.sample_cli import (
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


def main() -> int:
    init_db()
    with Session(engine) as session:
        # reports 먼저 (samples.prebaked_report_id FK 제약 충족)
        n_reports = load_prebaked_reports(session)
        n_samples = _seed_samples_table(session, _load_samples_yaml())
    print(f"OK prebaked reports={n_reports} samples={n_samples}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
