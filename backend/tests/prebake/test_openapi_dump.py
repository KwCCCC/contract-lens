from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import pytest

REPO_BACKEND = pathlib.Path(__file__).resolve().parents[2]


def _subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("UPSTAGE_API_KEY", "stub")
    env.setdefault("ADMIN_TOKEN", "stub")
    env.setdefault("LAWSEARCH_API_KEY", "stub")
    env.setdefault("LIBREOFFICE_PATH", "/usr/bin/soffice")
    return env


def test_dump_runs_and_writes_two_files(tmp_path: pathlib.Path) -> None:
    res = subprocess.run(
        [sys.executable, "-m", "app.prebake.openapi_dump"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env=_subprocess_env(),
    )
    assert res.returncode == 0, res.stderr
    assert (tmp_path / "openapi.json").exists()
    assert (tmp_path / "sse_schema.json").exists()


@pytest.fixture(scope="module")
def openapi_spec() -> dict[str, dict[str, dict[str, object]]]:
    path = REPO_BACKEND / "openapi.json"
    if not path.exists():
        subprocess.run(
            [sys.executable, "-m", "app.prebake.openapi_dump"],
            cwd=REPO_BACKEND,
            check=True,
            env=_subprocess_env(),
        )
    data: dict[str, dict[str, dict[str, object]]] = json.loads(path.read_text(encoding="utf-8"))
    return data


def test_openapi_has_all_endpoints(openapi_spec: dict[str, dict[str, dict[str, object]]]) -> None:
    paths = set(openapi_spec["paths"].keys())
    expected = {
        "/api/v1/jobs",
        "/api/v1/jobs/{job_id}/events",
        "/api/v1/jobs/{job_id}/cancel",
        "/api/v1/jobs/{job_id}/opt-in",
        "/api/v1/jobs/{job_id}/result",
        "/api/v1/reports/{report_id}",
        "/api/v1/samples",
        "/api/v1/samples/{sample_id}",
        "/api/v1/admin/stats",
        "/api/v1/admin/cost-distribution",
        "/api/v1/admin/per-api-stats",
        "/api/v1/admin/recent-errors",
        "/api/v1/config",
        "/healthz",
    }
    assert expected <= paths


def test_operation_ids_snake_case(
    openapi_spec: dict[str, dict[str, dict[str, object]]],
) -> None:
    import re

    pattern = re.compile(r"^[a-z][a-z0-9_]*$")
    for path, methods in openapi_spec["paths"].items():
        for verb, op in methods.items():
            if isinstance(op, dict) and "operationId" in op:
                op_id = op["operationId"]
                assert isinstance(op_id, str)
                assert pattern.match(op_id), (path, verb, op_id)


def test_sse_schema_has_discriminator() -> None:
    path = REPO_BACKEND / "sse_schema.json"
    if not path.exists():
        subprocess.run(
            [sys.executable, "-m", "app.prebake.openapi_dump"],
            cwd=REPO_BACKEND,
            check=True,
            env=_subprocess_env(),
        )
    schema = json.loads(path.read_text(encoding="utf-8"))
    assert "oneOf" in schema or "anyOf" in schema or "discriminator" in schema
