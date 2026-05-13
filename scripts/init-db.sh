#!/usr/bin/env bash
# fresh DB build — alembic 0001 까지 일괄 적용.
# 사용: bash scripts/init-db.sh
# - 출력 위치는 repo root 의 data/contract.db (alembic.ini 의 fallback path 가 아닌
#   DATABASE_URL 환경변수로 override 해 backend/data/ 가 아닌 repo root data/ 로 강제).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

mkdir -p "$ROOT/data"

cd "$ROOT/backend"
export DATABASE_URL="${DATABASE_URL:-sqlite:///$ROOT/data/contract.db}"

uv run alembic upgrade head
