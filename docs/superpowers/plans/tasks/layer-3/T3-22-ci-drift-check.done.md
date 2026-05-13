---
name: T3-22-ci-drift-check
layer: 3
spec_refs: [spec-1 §7.bis]
depends_on: [T3-19-openapi-dump, T0-15-ci-skeleton]
status: todo
---

# T3-22 — CI api-drift job

**Goal:** `.github/workflows/ci.yml` 에 `api-drift` job 추가. backend 의 openapi.json + sse_schema.json 을 다시 생성해 git diff 가 empty 아니면 fail. frontend gen 산출도 동일 검증.

## Files

- Modify: `.github/workflows/ci.yml` (api-drift job 추가)
- Create: `scripts/ci-drift-check.sh`
- Create: `tests/ci/test_drift_script.sh`

## Acceptance test

```bash
# scripts/ci-drift-check.sh smoke (local)
set -e
cd backend
uv run python -m app.prebake.openapi_dump
git diff --exit-code openapi.json sse_schema.json   # exit 0 expected

cd ../frontend
pnpm gen
git diff --exit-code src/types/                      # exit 0 expected
```

```yaml
# .github/workflows/ci.yml (excerpt)
api-drift:
  needs: backend-tests
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-python@v5
    - run: pip install uv && uv sync
    - run: bash scripts/ci-drift-check.sh
```

```python
# tests/ci/test_drift_script.py (drift 인위적 발생 시 fail)
import subprocess, pathlib

def test_drift_detection_introduces_failure(tmp_repo):
    # backend/openapi.json 에 noise 한 줄 삽입 후 script 실행 → exit code != 0
    p = pathlib.Path("backend/openapi.json")
    s = p.read_text()
    p.write_text(s.replace('"openapi"', '"openapi_noise"', 1))
    res = subprocess.run(["bash", "scripts/ci-drift-check.sh"], capture_output=True)
    assert res.returncode != 0
    p.write_text(s)  # restore
```

## DoD

- [ ] G-1: drift 인위 시 fail + drift 없을 시 pass — 2 case
- [ ] G-2: CI workflow yaml syntax valid (`act` or `yamllint`)
- [ ] G-3: bash strict mode (`set -euo pipefail`)
- [ ] G-4: spec-1 §7.bis 의 api-drift job 명세 1:1

## Implementation pointer

- `scripts/ci-drift-check.sh`:
  ```sh
  #!/usr/bin/env bash
  set -euo pipefail
  cd "$(git rev-parse --show-toplevel)"

  # backend openapi dump
  ( cd backend && uv run python -m app.prebake.openapi_dump )
  git diff --exit-code backend/openapi.json backend/sse_schema.json

  # frontend gen
  ( cd frontend && pnpm install --frozen-lockfile && pnpm gen )
  git diff --exit-code frontend/src/types/
  ```
- workflow needs: `backend-tests` 후 실행 (이미 install 된 deps 재사용)
- 실패 시 메시지: `"OpenAPI drift detected. Run 'cd backend && python -m app.prebake.openapi_dump' and commit."`
