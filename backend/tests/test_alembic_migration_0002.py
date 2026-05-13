from __future__ import annotations

from pathlib import Path

from alembic.config import Config
from sqlalchemy import create_engine

from alembic import command


def _make_config(db_url: str) -> Config:
    cfg_path = Path(__file__).resolve().parent.parent / "alembic.ini"
    cfg = Config(str(cfg_path))
    cfg.set_main_option("script_location", str(cfg_path.parent / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _cols(db_url: str) -> set[str]:
    eng = create_engine(db_url)
    with eng.connect() as c:
        return {r[1] for r in c.exec_driver_sql("PRAGMA table_info(jobs)").fetchall()}


def test_0002_upgrade_adds_jobs_columns(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    url = f"sqlite:///{db}"
    cfg = _make_config(url)
    command.upgrade(cfg, "head")
    cols = _cols(url)
    for name in ("report_id", "cache_key", "last_event_seq", "started_at"):
        assert name in cols, f"신규 컬럼 {name} 누락"
    for name in ("last_error_type", "last_error_detail", "current_stage_started_at", "source_kind"):
        assert name in cols, f"기존 컬럼 {name} 보존 실패"


def test_0002_downgrade_drops_only_new_columns(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    url = f"sqlite:///{db}"
    cfg = _make_config(url)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "0001")
    cols = _cols(url)
    for name in ("report_id", "cache_key", "last_event_seq", "started_at"):
        assert name not in cols, f"downgrade 후 {name} 잔존"
    for name in ("last_error_type", "last_error_detail"):
        assert name in cols, f"downgrade 후 {name} 손실"
