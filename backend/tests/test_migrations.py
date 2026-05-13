from __future__ import annotations

from pathlib import Path

import pytest
from alembic.config import Config

from alembic import command


@pytest.fixture
def alembic_cfg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Config:
    db = tmp_path / "mig.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db}")
    monkeypatch.setenv("UPSTAGE_API_KEY", "x")
    monkeypatch.setenv("ADMIN_TOKEN", "x" * 32)
    monkeypatch.setenv("LAWSEARCH_API_KEY", "x")
    monkeypatch.setenv("LIBREOFFICE_PATH", "/tmp/x")
    ini = Path(__file__).resolve().parents[1] / "alembic.ini"
    cfg = Config(str(ini))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db}")
    return cfg


def test_upgrade_then_downgrade_roundtrip(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "base")
    command.upgrade(alembic_cfg, "head")


def test_alembic_check_no_drift(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")
    command.check(alembic_cfg)
