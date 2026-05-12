#!/usr/bin/env bash
# claim 된 task 를 done 또는 blocked 로 전환. atomic rename.
# Usage:
#   scripts/release-task.sh <task-basename> <worker-id> done
#   scripts/release-task.sh <task-basename> <worker-id> block "사유 본문"

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

TASK="${1:-}"
WORKER="${2:-}"
ACTION="${3:-}"
REASON="${4:-}"
[[ -n "$TASK" && -n "$WORKER" && -n "$ACTION" ]] \
  || { echo "Usage: $0 <task> <worker> <done|block> [reason]" >&2; exit 2; }

LAYER_NUM="${TASK#T}"
LAYER_NUM="${LAYER_NUM%%-*}"
TASKS_DIR="docs/superpowers/plans/tasks/layer-$LAYER_NUM"

CLAIMED_PATH="$TASKS_DIR/${TASK}.claimed.${WORKER}.md"
[[ -f "$CLAIMED_PATH" ]] || { echo "FAIL: $CLAIMED_PATH 부재"; exit 1; }

case "$ACTION" in
  done)
    DONE_PATH="$TASKS_DIR/${TASK}.done.md"
    git mv "$CLAIMED_PATH" "$DONE_PATH"
    git commit -m "feat($TASK): done by $WORKER" --quiet || true
    echo "[OK] done: $DONE_PATH"
    ;;
  block)
    [[ -n "$REASON" ]] || { echo "FAIL: block 시 reason 필수."; exit 2; }
    BLOCKED_PATH="$TASKS_DIR/${TASK}.blocked.md"
    git mv "$CLAIMED_PATH" "$BLOCKED_PATH"
    {
      echo ""
      echo "## Block reason (worker=$WORKER, $(date -u +%Y-%m-%dT%H:%M:%SZ))"
      echo ""
      echo "$REASON"
    } >> "$BLOCKED_PATH"
    git add "$BLOCKED_PATH"
    git commit -m "chore($TASK): blocked by $WORKER" --quiet || true
    echo "[BLOCKED] $BLOCKED_PATH — 사용자 체크포인트 발동 필요."
    ;;
  *) echo "ACTION 은 done 또는 block."; exit 2 ;;
esac
