# 배포 절차 — Railway (backend) + Vercel (frontend)

본 문서는 시연 D-3 (2026-05-19) 직전에 운영자가 실행할 매뉴얼 절차다. D-81/D-83 결정에 따라 본 chain 의 자동 deploy 는 제외.

---

## 1. 사전 준비 (D-5 ~ D-3)

### Railway

- Railway 프로젝트 1개. service = `contract-magnifier-backend`
- Procfile (repo root): `web: cd backend && uvicorn app.main:app --workers 1 --host 0.0.0.0 --port $PORT`
- 환경변수 (Railway dashboard):
  - `UPSTAGE_API_KEY` — Upstage console
  - `ADMIN_TOKEN` — admin endpoint 가드
  - `DATABASE_URL` — `sqlite:///./data/contract.db` (volume 안 경로)
  - `OPT_IN_TTL_MIN=30`
  - `MAX_UPLOAD_MB=10` / `MAX_PAGES=30`
  - `ALLOWED_EXTENSIONS=.pdf`
- Persistent volume: `/app/backend/data` 마운트 (sqlite + chroma 영속)
- prebake 1회 실행 (배포 후): `railway run python -m app.prebake.seed_cli` + `railway run python -m app.prebake.sample_cli --no-mock` (staging T-S1)

### Vercel

- Vercel 프로젝트 1개. preset = Vite
- Root directory = `frontend`
- Build command = `pnpm build`
- Output directory = `dist`
- 환경변수:
  - `VITE_API_BASE=https://<railway-domain>` (backend URL)
- SPA fallback: `vercel.json` 또는 dashboard 의 rewrites 에 `[{"source": "/(.*)", "destination": "/"}]`
- Pretendard CDN = `index.html` 의 `<link rel="preconnect" href="https://cdn.jsdelivr.net">` 확인

---

## 2. 외부 wifi 수동 검증 체크리스트

시연 D-3 ~ D-1 사이에 시연 장소 wifi (또는 모바일 hotspot) 로 다음 모두 PASS:

- [ ] Vercel preview URL 접속 → LandingPage Hero + Hero 의 max_upload_mb/max_pages text rendering OK
- [ ] /api/v1/samples 응답 200 + 3 row
- [ ] Mode A: SampleCard click → ReportPage 4단 비교 패널 표시
- [ ] Mode B: 자기 sample PDF upload → SSE 9 stage 진행 (~30 sec) → ReportPage
- [ ] /admin → 401 → X-Admin-Token 입력 → 4 위젯 mount
- [ ] 모바일 768px (Chrome DevTools): SamplesSection 1 column stack OK

---

## 3. 시연 D-3 부터 auto-deploy off

D-3 (2026-05-19) 부터:

- Railway service 의 GitHub auto-deploy = off (dashboard Settings → Source)
- Vercel project 의 production branch auto-deploy = off (Settings → Git)
- 시연 종료 후 다시 on

이유: 시연 도중 main 푸시로 service 재시작되는 사고 방지.

---

## 4. 응급 롤백

- Railway: dashboard Deployments → 직전 deploy → "Redeploy"
- Vercel: dashboard Deployments → 직전 deploy → "Promote to Production"

---

## 5. 의존 task

- T-S1 (prebake real Upstage 1 cycle) — Railway backend 배포 후 1회
- T-S2 (sample HTML 미세조정) — T-S1 narrative diff mismatch 시
- T-S3 (Playwright e2e 실 실행) — chromium install + backend 가동 후
- T-S4 (Tier 2 라이브 cache miss 시연용 fixture) — backend 가동 후
