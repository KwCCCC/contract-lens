from __future__ import annotations

import json
from pathlib import Path

from alembic.config import Config
from sqlalchemy import create_engine
from sqlmodel import Session

from alembic import command
from app.api.schemas.report import ReportResponse
from app.models.report import Report


def _make_config(db_url: str) -> Config:
    cfg_path = Path(__file__).resolve().parent.parent / "alembic.ini"
    cfg = Config(str(cfg_path))
    cfg.set_main_option("script_location", str(cfg_path.parent / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _report_json(report_id: str, *, with_lawyer_cta: bool) -> str:
    risk_summary: dict[str, object] = {
        "level": "low",
        "total_clauses": 0,
        "red_count": 0,
        "amber_count": 0,
        "green_count": 0,
        "score": 100,
    }
    if with_lawyer_cta:
        risk_summary["lawyer_cta"] = True
    return json.dumps(
        {
            "id": report_id,
            "created_at": "2026-05-14T00:00:00",
            "original_filename": None,
            "risk_summary": risk_summary,
            "clauses": [],
        },
        ensure_ascii=False,
    )


def test_0003_strips_lawyer_cta_from_report_json(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 't.db'}"
    cfg = _make_config(url)
    command.upgrade(cfg, "0002")
    eng = create_engine(url)
    with Session(eng) as s:
        s.add(
            Report(
                id="rpt_x",
                clean_report=_report_json("rpt_x", with_lawyer_cta=True),
                sha256="a" * 64,
            )
        )
        s.commit()

    command.upgrade(cfg, "head")

    with Session(eng) as s:
        row = s.get(Report, "rpt_x")
        assert row is not None
        data = json.loads(row.clean_report)
        assert "lawyer_cta" not in data["risk_summary"]
        assert data["risk_summary"]["score"] == 100
        # 마이그레이션 후 현재 스키마(extra="forbid")로 검증 통과해야 한다
        ReportResponse.model_validate_json(row.clean_report)


def test_0003_leaves_lawyer_cta_free_reports_intact(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 't.db'}"
    cfg = _make_config(url)
    command.upgrade(cfg, "0002")
    eng = create_engine(url)
    clean = _report_json("rpt_ok", with_lawyer_cta=False)
    with Session(eng) as s:
        s.add(Report(id="rpt_ok", clean_report=clean, sha256="b" * 64))
        s.commit()

    command.upgrade(cfg, "head")

    with Session(eng) as s:
        row = s.get(Report, "rpt_ok")
        assert row is not None
        assert json.loads(row.clean_report) == json.loads(clean)
