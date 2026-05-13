#!/usr/bin/env bash
# worker 가 worktree 안에서 작업을 끝낸 뒤 호출.
# (1) worktree 의 작업 commit 검증 (2) main repo 로 git mv claimed → done
# (3) main 으로 worktree branch fast-forward merge (4) worktree 정리
#
# Usage:
#   cd <worktree dir>
#   scripts/finish-task.sh <task-basename> <worker-id>     # done
#   scripts/finish-task.sh <task-basename> <worker-id> block "사유"

set -euo pipefail

WT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TASK="${1:-}"
WORKER="${2:-}"
ACTION="${3:-done}"
REASON="${4:-}"
[[ -n "$TASK" && -n "$WORKER" ]] || { echo "Usage: $0 <task> <worker> [done|block] [reason]" >&2; exit 2; }

# main repo 경로 = worktree 의 ../upstage-hakathon
MAIN_REPO="${WT_ROOT%-${WORKER}}"
[[ -d "$MAIN_REPO/.git" ]] || { echo "FAIL: main repo $MAIN_REPO 부재" >&2; exit 1; }

BRANCH="${WORKER}/${TASK}"

# 0. worktree 의 모든 변경 commit 확인
cd "$WT_ROOT"
if [[ -n "$(git status --porcelain)" ]]; then
  echo "FAIL: worktree 에 uncommitted 변경 있음. 먼저 git add/commit 하세요." >&2
  git status -s
  exit 1
fi

if [[ "$ACTION" == "block" ]]; then
  [[ -n "$REASON" ]] || { echo "FAIL: block 시 reason 필수." >&2; exit 2; }
  cd "$MAIN_REPO"
  scripts/release-task.sh "$TASK" "$WORKER" block "$REASON"
  echo "[BLOCKED] worktree 는 유지 (사용자 호출 후 수동 정리)."
  exit 0
fi

# 1. main 에 worktree branch merge 시도 (rebase first)
cd "$WT_ROOT"
git fetch "$MAIN_REPO" main 2>/dev/null || true

# main 의 최신을 worktree 에 rebase
echo "[finish-task] rebasing $BRANCH onto main"
if ! git -c rebase.autoStash=true rebase "$MAIN_REPO/main" 2>&1 | tail -10; then
  echo "FAIL: rebase 충돌. worktree 에서 자율 해결 후 'git rebase --continue' 그리고 본 스크립트 재실행." >&2
  exit 1
fi

# 2. main repo 로 fast-forward merge
cd "$MAIN_REPO"
echo "[finish-task] merging $BRANCH → main"
if ! git merge --ff-only "$BRANCH" 2>&1 | tail -5; then
  echo "FAIL: ff merge 불가 (main 이 앞선 상태). worktree 에서 다시 rebase 시도하세요." >&2
  exit 1
fi

# 3. main 에서 task 파일 rename (claimed → done)
scripts/release-task.sh "$TASK" "$WORKER" done

# 4. worktree + branch 정리
echo "[finish-task] cleaning worktree + branch"
git worktree remove "$WT_ROOT" --force
git branch -D "$BRANCH" 2>/dev/null || true

echo "[OK] $TASK done by $WORKER, merged into main, worktree 정리 완료."
