#!/usr/bin/env bash
# 의존성 만족된 다음 todo 1개 출력. claimable 한 게 없으면 빈 출력 + exit 1.
# Usage: scripts/next-task.sh <layer-num>     # 예: scripts/next-task.sh 0
#
# 의존성 만족 = task frontmatter 의 depends_on 에 적힌 모든 task 가 .done.md 상태.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

LAYER="${1:-}"
[[ -n "$LAYER" ]] || { echo "Usage: $0 <layer-num>" >&2; exit 2; }

DIR="docs/superpowers/plans/tasks/layer-$LAYER"
[[ -d "$DIR" ]] || { echo "FAIL: $DIR 부재" >&2; exit 1; }

# 모든 todo 순회
shopt -s nullglob
for todo in "$DIR"/T*.todo.md; do
  base="$(basename "$todo" .todo.md)"
  # depends_on 추출 (frontmatter, [foo, bar] 형식)
  deps_line="$(awk '/^depends_on:/{print; exit}' "$todo")"
  deps="$(echo "$deps_line" | sed -E 's/^depends_on: \[(.*)\]/\1/' | tr ',' '\n' | tr -d ' ')"

  # 모든 dep 가 .done.md 인지 확인
  all_done=1
  for dep in $deps; do
    [[ -z "$dep" ]] && continue
    # dep 이 어느 layer 인지 (T<L>-... 의 L)
    dep_layer="${dep#T}"
    dep_layer="${dep_layer%%-*}"
    dep_dir="docs/superpowers/plans/tasks/layer-$dep_layer"
    if [[ ! -f "$dep_dir/${dep}.done.md" ]]; then
      all_done=0
      break
    fi
  done

  if [[ "$all_done" -eq 1 ]]; then
    echo "$base"
    exit 0
  fi
done

echo "" >&2
echo "[next-task] layer-$LAYER 에 claimable task 없음 (모두 done 또는 의존 미충족)." >&2
exit 1
