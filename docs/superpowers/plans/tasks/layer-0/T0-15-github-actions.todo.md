---
name: T0-15-github-actions
layer: 0
spec_refs: [spec-16 §7]
depends_on: [T0-13-pytest-conftest, T0-14-vitest-playwright]
status: todo
---

# T0-15 — GitHub Actions CI workflow

**Goal:** `.github/workflows/ci.yml` — 5 job 분리 (backend-lint / backend-typecheck / backend-unit / frontend-lint / frontend-unit) + path filter (backend/** ↔ frontend/** 분리 실행).

## Files

- Create: `.github/workflows/ci.yml`, `.github/dependabot.yml` (옵션 — pip + pnpm 주간 업데이트)

## Acceptance test

```bash
# 로컬 검증 (gh CLI)
gh workflow list
# ci 가 보여야 함 (push 후 검증, 본 task 는 yaml syntax + step 명령 dry-run)

# yaml syntax
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"
# job 5개 확인
python3 -c "
import yaml
d = yaml.safe_load(open('.github/workflows/ci.yml'))
jobs = list(d['jobs'].keys())
required = {'backend-lint','backend-typecheck','backend-unit','frontend-lint','frontend-unit'}
assert required <= set(jobs), f'missing: {required - set(jobs)}'
print('ok')
"
```

## DoD

- [ ] G-1: 위 명령 통과 + GitHub 에서 PR 생성 시 5 job 실행 (수동 확인)
- [ ] G-2: N/A
- [ ] G-3: actionlint (옵션 — `brew install actionlint && actionlint .github/workflows/ci.yml`) clean
- [ ] G-4: spec-16 §7 job 표 1:1, path filter (paths: `backend/**` 또는 `frontend/**`) 분리

## Implementation pointer

- spec-16 §7: 5 job 매트릭스
- python 셋업: `actions/setup-python@v5` + uv install (`pipx install uv`)
- node 셋업: `actions/setup-node@v4` + corepack + pnpm
- cache: actions/cache for uv venv (`~/.cache/uv`) + pnpm store (`~/.local/share/pnpm/store`)
- backend-unit: `cd backend && uv sync && uv run pytest --cov`
- frontend-unit: `cd frontend && pnpm install --frozen-lockfile && pnpm test --run`
- ai-drift CI job 은 Layer 3 (T3-22) 에서 추가 — 본 task 는 5 base job 만
