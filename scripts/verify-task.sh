#!/usr/bin/env bash
# DoD 4 게이트 일괄 검증. Layer 단위 또는 단일 task 단위 두 모드.
# Usage:
#   scripts/verify-task.sh layer-<N>          # Layer N 전체 검증
#   scripts/verify-task.sh task T<L>-<NN>     # 단일 task 검증

set -euo pipefail
IFS=$'\n\t'

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

MODE="${1:-}"
TARGET="${2:-}"

usage() {
  echo "Usage: $0 layer-<N> | task <T-id>" >&2
  exit 2
}

run_backend_lint() {
  echo "[G3] backend ruff + mypy --strict"
  (cd backend && uv run ruff check src/ tests/ && uv run mypy --strict src/)
}

run_backend_unit() {
  local pattern="${1:-tests/}"
  echo "[G2] backend pytest: $pattern"
  (cd backend && uv run pytest "$pattern" -v)
}

run_frontend_lint() {
  echo "[G3] frontend lint + typecheck"
  (cd frontend && pnpm lint && pnpm typecheck)
}

run_frontend_unit() {
  echo "[G2] frontend vitest"
  (cd frontend && pnpm test --run)
}

run_frontend_e2e() {
  echo "[G1+] frontend playwright"
  (cd frontend && pnpm exec playwright test)
}

run_spec_lint() {
  local layer="$1"
  echo "[G4] spec checklist lint (layer $layer)"
  # 각 layer 의 plan-layer-N.md 의 G-4 spec-checklist 항목을 grep/sqlite 명령으로 변환
  case "$layer" in
    0)
      [[ -d backend/src/app ]] || { echo "FAIL: backend scaffold 부재"; exit 1; }
      [[ -d frontend/src ]]    || { echo "FAIL: frontend scaffold 부재"; exit 1; }
      [[ -f backend/alembic/versions/0001_initial_schema.py ]] || { echo "FAIL: alembic 0001 부재"; exit 1; }
      grep -q -- '--paper' frontend/src/globals.css || { echo "FAIL: design tokens 부재"; exit 1; }
      ;;
    1)
      local cnt
      cnt=$(jq '. | length' data/seeds/standard.json)
      [[ "$cnt" -ge 18 ]] || { echo "FAIL: standard ≥18 미달 ($cnt)"; exit 1; }
      cnt=$(jq '. | length' data/seeds/case.json)
      [[ "$cnt" -ge 10 ]] || { echo "FAIL: case ≥10 미달 ($cnt)"; exit 1; }
      cnt=$(jq '. | length' data/seeds/stat.json)
      [[ "$cnt" -ge 5 ]]  || { echo "FAIL: stat ≥5 미달 ($cnt)"; exit 1; }
      ;;
    2)
      local row
      row=$(sqlite3 data/contract.db "SELECT COUNT(*) FROM reports WHERE id IN (SELECT prebaked_report_id FROM samples WHERE prebaked_report_id IS NOT NULL);")
      [[ "$row" -ge 3 ]] || { echo "FAIL: prebaked reports 미달 ($row)"; exit 1; }
      ;;
    3)
      [[ -f backend/openapi.json ]] || { echo "FAIL: openapi.json 부재"; exit 1; }
      (cd backend && uv run python -m app.prebake.openapi_dump > /tmp/openapi-new.json)
      diff -q backend/openapi.json /tmp/openapi-new.json || { echo "FAIL: openapi drift"; exit 1; }
      ;;
    4)
      [[ -f frontend/src/types/api.d.ts ]] || { echo "FAIL: frontend api types 부재"; exit 1; }
      ;;
    *) echo "Unknown layer: $layer"; exit 2 ;;
  esac
  echo "[G4] OK"
}

case "$MODE" in
  layer-0|layer-1|layer-2|layer-3|layer-4)
    layer_num="${MODE#layer-}"
    case "$layer_num" in
      0|1|2) run_backend_lint; run_backend_unit ;;
      3)     run_backend_lint; run_backend_unit; run_frontend_lint ;;
      4)     run_backend_lint; run_frontend_lint; run_frontend_unit; run_frontend_e2e ;;
    esac
    run_spec_lint "$layer_num"
    echo "[OK] verify $MODE"
    ;;
  task)
    [[ -n "$TARGET" ]] || usage
    echo "단일 task 검증은 task 의 acceptance_test frontmatter 참고."
    echo "TARGET=$TARGET"
    # 단순화: task 의 종속 모듈 디렉토리만 lint + unit
    ;;
  *) usage ;;
esac
