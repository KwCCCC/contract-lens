---
name: T0-18-scripts-helper
layer: 0
spec_refs: [plans/INDEX.md §step-3]
depends_on: [T0-01-monorepo-scaffold]
status: todo
notes: scripts 4종은 이미 plan 단계 1-step 에서 작성됨 — 본 task 는 chmod + 통합 smoke test 만
---

# T0-18 — scripts/ 4종 chmod + smoke test

**Goal:** `scripts/verify-task.sh` + `scripts/advance-layer.sh` + `scripts/spawn-worktree.sh` + `scripts/release-task.sh` 가 이미 작성됨 (plan 1-step). 본 task 는 (1) `chmod +x` 적용, (2) bash syntax 검증, (3) end-to-end smoke (가짜 task 1개 claim → done) 까지.

## Files

- Modify: `scripts/*.sh` 권한
- Create: `scripts/demo-task-cycle.sh` (smoke test, 1회용)

## Acceptance test

```bash
chmod +x scripts/*.sh
for s in scripts/*.sh; do bash -n "$s"; done
ls -la scripts/ | grep -E "^-rwx.*\.sh$" | wc -l   # 4 이상

# smoke cycle (가짜 task 로 atomic rename + worktree 검증)
mkdir -p docs/superpowers/plans/tasks/layer-0
echo "smoke" > docs/superpowers/plans/tasks/layer-0/T0-99-smoke.todo.md
git add docs/superpowers/plans/tasks/layer-0/T0-99-smoke.todo.md
git commit -m "chore: smoke task" --quiet

bash scripts/spawn-worktree.sh T0-99-smoke wt-smoke
test -f docs/superpowers/plans/tasks/layer-0/T0-99-smoke.claimed.wt-smoke.md
test -d ../upstage-hakathon-wt-smoke

bash scripts/release-task.sh T0-99-smoke wt-smoke done
test -f docs/superpowers/plans/tasks/layer-0/T0-99-smoke.done.md

# cleanup
git worktree remove ../upstage-hakathon-wt-smoke --force
git branch -D wt-smoke/T0-99-smoke
git rm docs/superpowers/plans/tasks/layer-0/T0-99-smoke.done.md
git commit -m "chore: cleanup smoke" --quiet
```

## DoD

- [ ] G-1: 위 smoke cycle 통과
- [ ] G-2: N/A
- [ ] G-3: `shellcheck scripts/*.sh` clean (warning 0)
- [ ] G-4: 4 스크립트 모두 executable + plans/INDEX.md 의 step 3 절차와 1:1

## Implementation pointer

- 4 스크립트의 본문은 plan 1-step 에서 이미 작성됨 — 본 task 는 검증만
- `git worktree` 호출은 본 repo 가 `genlab-tools` 가 아니므로 (CLAUDE.md gw 룰은 적용 안 됨) 직접 `git worktree add` 사용
- worktree 경로 = `${REPO_ROOT%/*}/upstage-hakathon-<worker-id>` (`upstage-hakathon/` 디렉토리 옆에 형제로)
- `.env` 와 `data/` 는 worktree 마다 symlink (data 공유 = SQLite + Chroma 단일 영속)
- atomic rename 의 race 안전성: `git mv` 가 git index 단일 트랜잭션. 동시 2 worker 가 같은 todo.md 를 mv 하면 두 번째 commit 시 conflict → 두 번째 worker 는 abort + 다른 todo 시도
