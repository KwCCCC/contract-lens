#!/usr/bin/env bash
# worker 한 명을 시작. next-task 자동 선택 + worktree 생성 + 진입 명령 출력.
#
# Usage: scripts/spawn-worker.sh <layer-num> <worker-suffix>
#   예: scripts/spawn-worker.sh 0 a   → wt-a 가 layer-0 의 다음 todo 를 잡음

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

LAYER="${1:-}"
SUFFIX="${2:-}"
[[ -n "$LAYER" && -n "$SUFFIX" ]] || { echo "Usage: $0 <layer-num> <worker-suffix>" >&2; exit 2; }

WORKER="wt-${SUFFIX}"

# 1. next claimable task
TASK="$(scripts/next-task.sh "$LAYER" 2>/dev/null || true)"
[[ -n "$TASK" ]] || { echo "FAIL: layer-$LAYER 에 claimable task 없음." >&2; exit 1; }

echo "[spawn-worker] layer=$LAYER worker=$WORKER task=$TASK"

# 2. spawn worktree (claim 포함)
scripts/spawn-worktree.sh "$TASK" "$WORKER"

WORKTREE_PATH="${REPO_ROOT%/*}/upstage-hakathon-${WORKER}"

cat <<EOF

==================================================================
worker $WORKER 준비 완료. 새 터미널에서 아래 실행:

  cd $WORKTREE_PATH
  claude

처음 메시지로 다음 한 줄 보내세요:

  WORKER mode. task=$TASK worker=$WORKER. CLAUDE.md §Worker mode 따라 자율 진행.

작업 완료 시 worker 가 자동으로:
  scripts/finish-task.sh $TASK $WORKER done
  → main 으로 rebase + merge + worktree 정리.

막힘 발생 시:
  scripts/finish-task.sh $TASK $WORKER block "사유"
==================================================================
EOF
