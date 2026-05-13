#!/usr/bin/env bash
# 의존성 만족된 다음 todo 1개 출력. claimable 한 게 없으면 빈 출력 + exit 1.
# Usage: scripts/next-task.sh [layer-num]
#   인자 없으면 모든 layer 순회 (cross-layer 병렬 모드, M-4 갱신 후 디폴트)
#   인자 = 0~4 면 해당 layer 만 (legacy mode)

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

LAYER="${1:-}"

if [[ -n "$LAYER" ]]; then
  DIRS=("docs/superpowers/plans/tasks/layer-$LAYER")
else
  DIRS=(docs/superpowers/plans/tasks/layer-{0,1,2,3,4})
fi

# done set
DONE_FILE="$(mktemp)"
trap 'rm -f "$DONE_FILE"' EXIT
for d in docs/superpowers/plans/tasks/layer-*/T*.done.md; do
  [[ -f "$d" ]] && basename "$d" .done.md >> "$DONE_FILE"
done

shopt -s nullglob
for dir in "${DIRS[@]}"; do
  [[ -d "$dir" ]] || continue
  for todo in "$dir"/T*.todo.md; do
    base="$(basename "$todo" .todo.md)"
    deps_line="$(awk '/^depends_on:/{sub(/^depends_on: /,""); print; exit}' "$todo")"
    deps="$(echo "$deps_line" | sed -E 's/^\[(.*)\]$/\1/' | tr ',' '\n' | sed 's/^ *//;s/ *$//')"
    all_done=1
    for dep in $deps; do
      [[ -z "$dep" ]] && continue
      # full name 정확 일치 우선, 미일치 시 prefix 매칭 (`T3-21` ↔ `T3-21-openapi-fetch-client`)
      if grep -Fxq "$dep" "$DONE_FILE"; then
        continue
      fi
      if grep -Eq "^${dep}(-|$)" "$DONE_FILE"; then
        continue
      fi
      all_done=0
      break
    done
    if [[ "$all_done" -eq 1 ]]; then
      echo "$base"
      exit 0
    fi
  done
done

echo "[next-task] claimable task 없음 (모두 done 또는 의존 미충족)." >&2
exit 1
