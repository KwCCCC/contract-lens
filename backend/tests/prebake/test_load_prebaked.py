"""prebaked report seed 적재 (배포 startup) 단위 test."""
from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.models.report import Report
from app.models.sample import Sample
from app.prebake.load_prebaked import load_prebaked_reports, load_prebaked_sse_paths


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


def test_load_prebaked_sse_paths_updates_sample(
    engine: Engine, tmp_path: Path
) -> None:
    # seed_dir 안에 sample-A.json 생성
    seed_dir = tmp_path / "prebaked_sse"
    seed_dir.mkdir()
    (seed_dir / "sample-A.json").write_text("{}", encoding="utf-8")

    # DB 에 Sample 삽입 (prebaked_report_id 없이 최소 필드만)
    with Session(engine) as s:
        s.add(
            Sample(
                id="sample-A",
                title="테스트 샘플",
                industry="labor",
                description="desc",
                risk_summary="요약",
            )
        )
        s.commit()

    # session_factory: () -> Session 형태로 구성
    def session_factory() -> Session:
        return Session(engine)

    n = load_prebaked_sse_paths(session_factory, seed_dir=seed_dir)

    assert n == 1
    with Session(engine) as s:
        row = s.get(Sample, "sample-A")
        assert row is not None
        assert row.sse_recording_path is not None
        assert Path(row.sse_recording_path).is_absolute()
        assert row.sse_recording_path.endswith("sample-A.json")


def test_load_prebaked_sse_paths_missing_dir_returns_zero(
    engine: Engine, tmp_path: Path
) -> None:
    def session_factory() -> Session:
        return Session(engine)

    n = load_prebaked_sse_paths(session_factory, seed_dir=tmp_path / "nonexistent")
    assert n == 0


def test_load_prebaked_sse_paths_skips_unknown_sample(
    engine: Engine, tmp_path: Path
) -> None:
    seed_dir = tmp_path / "prebaked_sse"
    seed_dir.mkdir()
    (seed_dir / "unknown-id.json").write_text("{}", encoding="utf-8")

    def session_factory() -> Session:
        return Session(engine)

    n = load_prebaked_sse_paths(session_factory, seed_dir=seed_dir)
    assert n == 0
