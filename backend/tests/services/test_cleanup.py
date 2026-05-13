from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from app.services.cleanup import Outcome, cleanup_after_pipeline


def _make_tmp_file() -> Path:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as f:
        f.write(b"%PDF-1.4")
        return Path(f.name)


def test_cleanup_success_removes_tmp() -> None:
    p = _make_tmp_file()
    cleanup_after_pipeline("j-1", Outcome.SUCCESS, p)
    assert not p.exists()


def test_cleanup_cancel_removes_tmp() -> None:
    p = _make_tmp_file()
    cleanup_after_pipeline("j-2", Outcome.CANCEL, p)
    assert not p.exists()


def test_cleanup_failed_removes_tmp() -> None:
    p = _make_tmp_file()
    cleanup_after_pipeline("j-3", Outcome.FAILED, p)
    assert not p.exists()


def test_cleanup_sigterm_removes_tmp() -> None:
    p = _make_tmp_file()
    cleanup_after_pipeline("j-4", Outcome.SIGTERM, p)
    assert not p.exists()


def test_cleanup_idempotent_when_tmp_already_gone() -> None:
    p = _make_tmp_file()
    p.unlink()
    cleanup_after_pipeline("j-5", Outcome.FAILED, p)


def test_cleanup_swallow_unlink_oserror(monkeypatch: pytest.MonkeyPatch) -> None:
    p = _make_tmp_file()

    def boom(self: Path, *, missing_ok: bool = False) -> None:
        raise OSError("permission")

    monkeypatch.setattr(Path, "unlink", boom)
    cleanup_after_pipeline("j-6", Outcome.FAILED, p)
    monkeypatch.undo()
    p.unlink(missing_ok=True)


def test_outcome_enum_size() -> None:
    assert len(list(Outcome)) == 4
