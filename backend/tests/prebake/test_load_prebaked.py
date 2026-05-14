"""prebaked report seed 적재 (배포 startup) 단위 test."""
from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.models.report import Report
from app.prebake.load_prebaked import load_prebaked_reports


def test_load_prebaked_reports_upserts(engine: Engine, tmp_path: Path) -> None:
    seed = tmp_path / "prebaked_reports.json"
    seed.write_text(
        json.dumps(
            [
                {"id": "rpt_sample-1-normal", "clean_report": '{"v": 1}'},
                {"id": "rpt_sample-2-warn", "clean_report": '{"v": 2}'},
            ]
        ),
        encoding="utf-8",
    )
    with Session(engine) as s:
        n = load_prebaked_reports(s, seed)
        assert n == 2
        ids = {r.id for r in s.exec(select(Report)).all()}
    assert ids == {"rpt_sample-1-normal", "rpt_sample-2-warn"}


def test_load_prebaked_reports_idempotent_overwrites(
    engine: Engine, tmp_path: Path
) -> None:
    seed = tmp_path / "prebaked_reports.json"
    seed.write_text(
        json.dumps([{"id": "rpt_x", "clean_report": '{"v": 1}'}]), encoding="utf-8"
    )
    with Session(engine) as s:
        load_prebaked_reports(s, seed)
    seed.write_text(
        json.dumps([{"id": "rpt_x", "clean_report": '{"v": 2}'}]), encoding="utf-8"
    )
    with Session(engine) as s:
        load_prebaked_reports(s, seed)
        rows = s.exec(select(Report)).all()
    assert len(rows) == 1
    assert json.loads(rows[0].clean_report) == {"v": 2}


def test_load_prebaked_reports_missing_file_returns_zero(
    engine: Engine, tmp_path: Path
) -> None:
    with Session(engine) as s:
        assert load_prebaked_reports(s, tmp_path / "nope.json") == 0
