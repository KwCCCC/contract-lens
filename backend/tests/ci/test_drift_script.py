from __future__ import annotations

import os
import pathlib
import shutil
import subprocess

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "ci-drift-check.sh"
OPENAPI = REPO_ROOT / "backend" / "openapi.json"


def _git_clean(*paths: pathlib.Path) -> bool:
    res = subprocess.run(
        ["git", "diff", "--exit-code", "--", *[str(p) for p in paths]],
        cwd=REPO_ROOT,
        capture_output=True,
    )
    return res.returncode == 0


@pytest.fixture(autouse=True)
def _require_clean_drift_targets() -> None:
    if not _git_clean(OPENAPI):
        pytest.skip("openapi.json has uncommitted drift; commit before running CI drift tests")


def test_drift_script_passes_when_no_drift() -> None:
    if shutil.which("pnpm") is None:
        pytest.skip("pnpm 미설치 환경 — ci-drift-check.sh 전체 실행 불가")
    assert SCRIPT.exists(), SCRIPT
    res = subprocess.run(["bash", str(SCRIPT)], cwd=REPO_ROOT, capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr


def test_drift_script_fails_when_openapi_modified(tmp_path: pathlib.Path) -> None:
    original = OPENAPI.read_text(encoding="utf-8")
    backup = tmp_path / "openapi.json.bak"
    backup.write_text(original, encoding="utf-8")
    try:
        OPENAPI.write_text(original.replace('"openapi"', '"openapi_noise"', 1), encoding="utf-8")
        env = os.environ.copy()
        env["SKIP_REGEN"] = "1"
        res = subprocess.run(
            ["bash", str(SCRIPT)],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            env=env,
        )
        assert res.returncode != 0, "drift script should fail when committed openapi.json drifts"
    finally:
        OPENAPI.write_text(backup.read_text(encoding="utf-8"), encoding="utf-8")
