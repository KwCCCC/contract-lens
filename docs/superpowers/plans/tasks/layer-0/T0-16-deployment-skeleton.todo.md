---
name: T0-16-deployment-skeleton
layer: 0
spec_refs: [spec-1 §7, spec-6 §7.0]
depends_on: [T0-09-app-factory]
status: todo
---

# T0-16 — Railway + Vercel deployment skeleton

**Goal:** `Procfile` (`uvicorn --workers 1` 강제), `railway.toml` (healthcheck /healthz + volume mount /data), `vercel.json` (SPA rewrite), `docs/deployment.md` (env 매트릭스 + 시연 D-3 auto-deploy off 절차).

## Files

- Create: `Procfile`, `railway.toml`, `vercel.json`, `docs/deployment.md`

## Acceptance test

```bash
grep -q -- "--workers 1" Procfile
grep -q -- "uvicorn app.main:app" Procfile

python3 -c "
import tomllib
d = tomllib.loads(open('railway.toml').read())
assert d['deploy']['healthcheckPath'] == '/healthz'
assert any(v['mountPath'] == '/data' for v in d.get('mounts', []))
print('ok')
"

python3 -c "
import json
d = json.loads(open('vercel.json').read())
# SPA fallback rewrite
assert any(r['destination'] == '/index.html' for r in d.get('rewrites', []))
print('ok')
"

# preview deploy 는 사용자 수동 (Railway/Vercel 가입 + repo 연결 + env 입력)
```

## DoD

- [ ] G-1: 위 명령 통과 + Railway preview deploy 가 `/healthz` 응답 200 (사용자 수동 검증)
- [ ] G-2: N/A
- [ ] G-3: TOML/JSON 문법 valid
- [ ] G-4: spec-1 §7 의 deployment 결정 (Railway backend + Vercel frontend + uvicorn workers=1 강제 + /data volume) 1:1. spec-6 §7.0 의 prebake 산출물 영속 경로 (`/data/contract.db`, `/data/chroma/`) 가 `railway.toml` mount 와 정합

## Implementation pointer

- spec-1 §7 grill 결정: `uvicorn app.main:app --workers 1 --host 0.0.0.0 --port $PORT`
- railway.toml:
  ```toml
  [build]
  builder = "NIXPACKS"

  [deploy]
  startCommand = "uvicorn app.main:app --workers 1 --host 0.0.0.0 --port $PORT"
  healthcheckPath = "/healthz"
  healthcheckTimeout = 30
  restartPolicyType = "ON_FAILURE"

  [[mounts]]
  mountPath = "/data"
  ```
  + production env override: `DATABASE_URL=sqlite:////data/contract.db`, `CHROMA_PATH=/data/chroma`
- vercel.json:
  ```json
  {
    "rewrites": [
      { "source": "/api/(.*)", "destination": "https://api.example.com/api/$1" },
      { "source": "/(.*)", "destination": "/index.html" }
    ],
    "buildCommand": "cd frontend && pnpm install --frozen-lockfile && pnpm gen && pnpm build",
    "outputDirectory": "frontend/dist"
  }
  ```
- `docs/deployment.md`:
  - Railway: project 생성 → repo 연결 → env 입력 (UPSTAGE_API_KEY 등) → volume mount /data → prebake 산출 (SQLite + Chroma) 1회 SCP 또는 Railway Console upload
  - Vercel: frontend dir = `frontend`, build command = `pnpm install && pnpm gen && pnpm build`, env = `VITE_API_BASE=https://api...`
  - 시연 D-3 (2026-05-12) auto-deploy off: Railway "Pause" + Vercel disable auto-deployments
