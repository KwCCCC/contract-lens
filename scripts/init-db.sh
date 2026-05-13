#!/usr/bin/env bash
# fresh DB build — alembic 0001 + Chroma 3 collection 일괄 적용.
# 사용: bash scripts/init-db.sh
# - SQLite 출력: repo root data/contract.db (DATABASE_URL override).
# - Chroma 출력: repo root data/chroma (3 collection: standards / precedents / stats).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

mkdir -p "$ROOT/data"

cd "$ROOT/backend"
export DATABASE_URL="${DATABASE_URL:-sqlite:///$ROOT/data/contract.db}"
export CHROMA_PATH="${CHROMA_PATH:-$ROOT/data/chroma}"

uv run alembic upgrade head
PYTHONPATH="$ROOT/backend/src" uv run python -c "from app.chroma_init import init_collections, verify_collections; init_collections('$CHROMA_PATH'); verify_collections('$CHROMA_PATH')"
