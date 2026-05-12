#!/usr/bin/env bash
# 자율 워크트리 생성. atomic rename (claim) 도 함께 처리.
# Usage:
#   scripts/spawn-worktree.sh <task-file-basename> <worker-id>
#     e.g. scripts/spawn-worktree.sh T0-01-monorepo-scaffold wt-a

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

TASK="${1:-}"
WORKER="${2:-}"
[[ -n "$TASK" && -n "$WORKER" ]] || { echo "Usage: $0 <task-basename> <worker-id>" >&2; exit 2; }
[[ "$WORKER" =~ ^wt-[a-z0-9-]+$ ]] || { echo "worker id 는 wt-* 형식." >&2; exit 2; }

LAYER="${TASK%%-*}"          # T0-01-foo → T0
LAYER_NUM="${LAYER#T}"        # T0 → 0
TASKS_DIR="docs/superpowers/plans/tasks/layer-$LAYER_NUM"

TODO_PATH="$TASKS_DIR/${TASK}.todo.md"
[[ -f "$TODO_PATH" ]] || { echo "FAIL: $TODO_PATH 부재 (이미 claim 됨?)" >&2; exit 1; }

# 1. atomic rename (git index 보호로 race 방지)
CLAIMED_PATH="$TASKS_DIR/${TASK}.claimed.${WORKER}.md"
git mv "$TODO_PATH" "$CLAIMED_PATH"
git commit -m "chore(tasks): claim $TASK by $WORKER" --quiet

# 2. worktree 생성
WORKTREE_PATH="${REPO_ROOT%/*}/upstage-hakathon-${WORKER}"
BRANCH="${WORKER}/${TASK}"
[[ -d "$WORKTREE_PATH" ]] && { echo "FAIL: $WORKTREE_PATH 가 이미 존재."; exit 1; }
git worktree add "$WORKTREE_PATH" -b "$BRANCH"

# 3. .env symlink (.env 파일은 gitignore 대상이라 worktree 마다 공유)
[[ -f "$REPO_ROOT/.env" ]] && ln -s "$REPO_ROOT/.env" "$WORKTREE_PATH/.env"
[[ -d "$REPO_ROOT/data" ]] && ln -s "$REPO_ROOT/data" "$WORKTREE_PATH/data"

echo "[OK] worktree 생성: $WORKTREE_PATH (branch $BRANCH, claim $CLAIMED_PATH)"
