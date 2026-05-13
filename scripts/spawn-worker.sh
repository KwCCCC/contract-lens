#!/usr/bin/env bash
# worker 한 명 시작. cross-layer next-task 자동 선택 + worktree 생성.
# suffix 안 주면 random 생성. layer 인자 없으면 모든 layer 에서 next.
#
# Usage:
#   scripts/spawn-worker.sh                   # random suffix, cross-layer
#   scripts/spawn-worker.sh <suffix>          # 지정 suffix, cross-layer
#   scripts/spawn-worker.sh <suffix> <layer>  # 지정 suffix, 단일 layer (legacy)

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

SUFFIX="${1:-$(date +%s | tail -c 5)$(printf '%x' $RANDOM | head -c 2)}"
LAYER="${2:-}"

WORKER="wt-${SUFFIX}"

# 동일 worktree 가 이미 있으면 random retry
attempt=0
while [[ -d "${REPO_ROOT%/*}/upstage-hakathon-${WORKER}" ]] && [[ "$attempt" -lt 5 ]]; do
  SUFFIX="$(date +%s%N | tail -c 6)"
  WORKER="wt-${SUFFIX}"
  attempt=$((attempt+1))
done

if [[ -n "$LAYER" ]]; then
  TASK="$(scripts/next-task.sh "$LAYER" 2>/dev/null || true)"
else
  TASK="$(scripts/next-task.sh 2>/dev/null || true)"
fi

[[ -n "$TASK" ]] || { echo "FAIL: claimable task 없음." >&2; exit 1; }

scripts/spawn-worktree.sh "$TASK" "$WORKER" >&2

WORKTREE_PATH="${REPO_ROOT%/*}/upstage-hakathon-${WORKER}"

# stdout 로 worker 정보 single-line JSON 출력 (claude 가 파싱)
printf '{"worker":"%s","task":"%s","worktree":"%s"}\n' "$WORKER" "$TASK" "$WORKTREE_PATH"
