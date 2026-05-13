#!/usr/bin/env bash
# worker 한 명 시작. cross-layer next-task 자동 선택 + worktree + 진입 안내.
#
# Usage:
#   scripts/spawn-worker.sh <worker-suffix>            # 모든 layer 에서 next claimable
#   scripts/spawn-worker.sh <worker-suffix> <layer>    # 해당 layer 에서만 (legacy)

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

SUFFIX="${1:-}"
LAYER="${2:-}"
[[ -n "$SUFFIX" ]] || { echo "Usage: $0 <worker-suffix> [layer-num]" >&2; exit 2; }

WORKER="wt-${SUFFIX}"

if [[ -n "$LAYER" ]]; then
  TASK="$(scripts/next-task.sh "$LAYER" 2>/dev/null || true)"
else
  TASK="$(scripts/next-task.sh 2>/dev/null || true)"
fi

[[ -n "$TASK" ]] || { echo "FAIL: claimable task 없음." >&2; exit 1; }

echo "[spawn-worker] worker=$WORKER task=$TASK"
scripts/spawn-worktree.sh "$TASK" "$WORKER"

WORKTREE_PATH="${REPO_ROOT%/*}/upstage-hakathon-${WORKER}"

cat <<EOF

==================================================================
worker $WORKER 준비 완료. 새 터미널에서:

  cd $WORKTREE_PATH
  claude

claude 첫 메시지로:

  WORKER mode. task=$TASK worker=$WORKER. CLAUDE.md §10 따라 자율 진행.

완료 시 worker 가 자동:
  scripts/finish-task.sh $TASK $WORKER done
==================================================================
EOF
