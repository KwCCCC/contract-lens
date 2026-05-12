#!/usr/bin/env bash
# 다음 layer 진입 게이트. 현 layer 의 모든 task done.md + plan-layer-<현>.md DoD 통과 확인 후
# plan-layer-<다음>.md 의 task 들의 .lock 파일 제거 (claim 가능 상태 토글).
# Usage:
#   scripts/advance-layer.sh <next-layer>
#     e.g. scripts/advance-layer.sh 1   # Layer 0 종료 → Layer 1 잠금 해제

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

NEXT="${1:-}"
[[ -n "$NEXT" ]] || { echo "Usage: $0 <next-layer-N>" >&2; exit 2; }
[[ "$NEXT" =~ ^[0-4]$ ]] || { echo "Layer 는 0-4 사이." >&2; exit 2; }
PREV=$((NEXT - 1))

TASKS_DIR="docs/superpowers/plans/tasks"
PREV_DIR="$TASKS_DIR/layer-$PREV"
NEXT_DIR="$TASKS_DIR/layer-$NEXT"

if [[ $PREV -ge 0 ]]; then
  # 1. 이전 layer 의 todo / claimed / blocked 가 0 이어야 함
  local_count() { find "$PREV_DIR" -maxdepth 1 -name "T${PREV}-*.${1}.md" 2>/dev/null | wc -l | tr -d ' '; }
  TODO=$(local_count todo)
  CLAIMED=$(find "$PREV_DIR" -maxdepth 1 -name "T${PREV}-*.claimed.*.md" 2>/dev/null | wc -l | tr -d ' ')
  BLOCKED=$(local_count blocked)
  DONE=$(local_count done)
  echo "Layer $PREV status: todo=$TODO / claimed=$CLAIMED / blocked=$BLOCKED / done=$DONE"
  if [[ "$TODO" != "0" || "$CLAIMED" != "0" || "$BLOCKED" != "0" ]]; then
    echo "FAIL: layer $PREV 가 마무리되지 않음."
    exit 1
  fi

  # 2. plan-layer-<PREV>.md DoD 게이트 4종
  "$REPO_ROOT/scripts/verify-task.sh" "layer-$PREV"
fi

# 3. 다음 layer 의 task 잠금 해제
[[ -d "$NEXT_DIR" ]] || { echo "FAIL: $NEXT_DIR 부재. plan 단계 2-step 에서 task 파일 생성 필요."; exit 1; }
# .lock 파일이 있으면 제거 (자율 워크트리 가 차지하지 못하도록 임시 잠금했던 것)
find "$NEXT_DIR" -name "*.lock" -delete 2>/dev/null || true
echo "[OK] layer $NEXT 잠금 해제 — todo 파일 $(find "$NEXT_DIR" -name "T${NEXT}-*.todo.md" | wc -l | tr -d ' ') 개 claimable."
