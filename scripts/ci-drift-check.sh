#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT"

DRIFT_FILES=(
  backend/openapi.json
  backend/sse_schema.json
  frontend/src/api/openapi.ts
  frontend/src/api/events.ts
  frontend/src/api/events.zod.ts
)

if [[ "${SKIP_REGEN:-0}" != "1" ]]; then
  (
    cd backend
    uv run python -m app.prebake.openapi_dump
  )

  (
    cd frontend
    pnpm install --frozen-lockfile
    pnpm gen
  )
fi

if ! git diff --exit-code -- "${DRIFT_FILES[@]}"; then
  echo
  echo "OpenAPI/SSE drift detected." >&2
  echo "Run 'cd backend && uv run python -m app.prebake.openapi_dump'" >&2
  echo "and 'cd frontend && pnpm gen', then commit the regenerated files." >&2
  exit 1
fi

echo "api-drift: OK"
