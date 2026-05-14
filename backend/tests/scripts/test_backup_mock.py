from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.seed_collect.backup_mock import backup_seeds


def test_backup_moves_files_to_mock_dir(tmp_path: Path) -> None:
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    (seed_dir / "precedents.json").write_text('[{"id":"case_1"}]', encoding="utf-8")
    (seed_dir / "stat.json").write_text('[{"id":"stat-x-2025"}]', encoding="utf-8")
    (seed_dir / "standard.json").write_text('[{"id":"std-x-y-001"}]', encoding="utf-8")

    result = backup_seeds(seed_dir)

    mock_dir = seed_dir / "_mock"
    assert mock_dir.exists()
    assert json.loads((mock_dir / "precedents.mock.json").read_text("utf-8")) == [{"id": "case_1"}]
    assert json.loads((mock_dir / "stat.mock.json").read_text("utf-8")) == [{"id": "stat-x-2025"}]
    assert json.loads((mock_dir / "standard.mock.json").read_text("utf-8")) == [{"id": "std-x-y-001"}]
    assert (mock_dir / "README.md").exists()

    assert json.loads((seed_dir / "precedents.json").read_text("utf-8")) == []
    assert json.loads((seed_dir / "stat.json").read_text("utf-8")) == []
    assert json.loads((seed_dir / "standard.json").read_text("utf-8")) == []

    assert result["precedents"] == 1
    assert result["stat"] == 1
    assert result["standard"] == 1


def test_backup_refuses_if_mock_dir_already_exists(tmp_path: Path) -> None:
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    (seed_dir / "_mock").mkdir()
    (seed_dir / "precedents.json").write_text("[]", "utf-8")
    (seed_dir / "stat.json").write_text("[]", "utf-8")
    (seed_dir / "standard.json").write_text("[]", "utf-8")

    with pytest.raises(FileExistsError):
        backup_seeds(seed_dir)
