---
name: T4-34-prod-deploy-dry
layer: 4
spec_refs: [spec-1 §7]
depends_on: [T4-33]
status: todo
---

# T4-34 — Production deploy dry run (Railway + Vercel)

**Goal:** Railway preview deploy + Vercel preview deploy 가 실 endpoint hit + Mode A 시연 가능 + 시연 D-3 부터 auto-deploy off.

## Files

- Modify: `railway.toml` (있으면), `vercel.json` (있으면), `.github/workflows/*` (있으면 — auto-deploy 트리거)
- Create: `docs/deploy-checklist.md`

## Acceptance test

```bash
# 1. Railway production deploy
railway up --detach
sleep 60
RAIL_URL=$(railway domain --json | jq -r .url)
curl -fsS "$RAIL_URL/healthz" | jq -e '.status == "ok"'
curl -fsS "$RAIL_URL/api/v1/config" | jq -e '.maxFileSizeMb == 30'

# data 영속 검증 — sample 3 prebaked report 존재
curl -fsS "$RAIL_URL/api/v1/samples" | jq -e 'length == 3'
curl -fsS "$RAIL_URL/api/v1/reports/sample-1-normal" | jq -e '.clauses | length > 0'

# 2. Vercel production deploy
vercel deploy --prod --yes
VRC_URL=$(vercel ls --prod --json | jq -r '.[0].url')
curl -fsS "https://$VRC_URL/" | grep -q '<div id="root">'

# SPA deep link
curl -fsS -o /dev/null -w '%{http_code}' "https://$VRC_URL/reports/sample-1-normal" | grep -q '200'

# Pretendard 폰트 로드
curl -fsS "https://$VRC_URL/" | grep -qi 'pretendard'

# 3. Mode A 외부 wifi 수동 검증 — 별도 사람 검증
echo "Manual: open https://$VRC_URL/ 외부 wifi 환경에서 sample 1 클릭 → report 표시"

# 4. auto-deploy off 검증 (D-3 = 2026-05-12 부터)
# Railway: project setting "Deploy on push" = off
# Vercel: project setting "Auto deploy" main branch = off
# 검증 = git push --dry-run 후 hook 미발생
```

## DoD

- [ ] G-1: 위 5 항목 통과 (healthz / config / samples / Vercel root / deep link)
- [ ] G-2: data 영속 (Railway persistent volume 마운트 검증)
- [ ] G-3: lint/typecheck clean
- [ ] G-4: spec-1 §7 의 deploy 요건 + 시연 D-3 부터 auto-deploy off

## Implementation pointer

- Railway: `data/contract.db` 와 `data/chroma/` 를 persistent volume `/data` 에 mount. `DATABASE_URL=sqlite:////data/contract.db`, `CHROMA_PATH=/data/chroma`
- Vercel: `vercel.json` 의 SPA fallback rewrite `{"source": "/(.*)", "destination": "/index.html"}` 또는 framework preset "Vite"
- Pretendard 는 `index.html` 의 link tag 또는 CSS @import — CDN 도메인 화이트리스트 확인
- auto-deploy off 절차 = README 또는 `docs/deploy-checklist.md` 에 명문화
- 본 task 의 자동 검증은 시연 D-1 / D-0 에 1회 실행. 매 PR 마다는 X
