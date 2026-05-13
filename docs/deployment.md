# 배포 가이드

본 문서는 계약돋보기 데모의 production deploy 절차를 정리한다. Railway (backend) + Vercel (frontend) 조합 기준.

## 1. Railway (backend)

### 1.1 초기 설정

1. Railway project 생성 → GitHub repo 연결
2. Service root directory = repo root (Nixpacks 가 `Procfile` 또는 `railway.toml` 자동 감지)
3. Volume mount 추가: `mountPath = /data` (`railway.toml` 의 `[[mounts]]` 와 정합)
4. Healthcheck path = `/healthz` (`railway.toml` 의 `[deploy].healthcheckPath`)
5. 환경변수 입력:

| 변수 | 값 |
|---|---|
| `UPSTAGE_API_KEY` | Upstage Console 발급 키 |
| `ADMIN_TOKEN` | 32자 이상 무작위 토큰 |
| `LAWSEARCH_API_KEY` | LAWSearch API 키 |
| `LIBREOFFICE_PATH` | `/usr/bin/soffice` (Nixpacks libreoffice 모듈 설치 후) |
| `DATABASE_URL` | `sqlite:////data/contract.db` |
| `CHROMA_PATH` | `/data/chroma` |
| `LOG_LEVEL` | `INFO` |
| `CORS_ALLOWED_ORIGINS` | Vercel frontend 도메인 (e.g. `https://contract-magnifier.vercel.app`) |

### 1.2 Prebake 산출물 업로드

본 데모는 sample 3건의 분석 결과를 SQLite + Chroma 에 미리 적재한 상태로 시연한다. local 에서 prebake 한 뒤 Railway volume 으로 업로드:

```bash
# local prebake (T2-20 완료 후)
bash scripts/init-db.sh
uv run python scripts/prebake_samples.py

# Railway volume 업로드 (Railway Console > Volume > Upload)
# - data/contract.db → /data/contract.db
# - data/chroma/    → /data/chroma/
```

## 2. Vercel (frontend)

### 2.1 초기 설정

1. Vercel project 생성 → GitHub repo 연결
2. Root directory = repo root (Vercel 이 `vercel.json` 의 `buildCommand` + `outputDirectory` 사용)
3. 환경변수:

| 변수 | 값 |
|---|---|
| `VITE_API_BASE` | Railway backend URL (e.g. `https://contract-magnifier-backend.up.railway.app`) |

### 2.2 SPA fallback

`vercel.json` 의 두 번째 rewrite (`/(.*)` → `/index.html`) 가 react-router-dom 의 client-side route 를 모두 SPA index 로 fallthrough.

## 3. 시연 D-3 auto-deploy off

시연 직전 (제출 마감 ~D-3) 의 코드 변경이 production 에 새 deploy 를 트리거 하지 않도록 차단:

- Railway: Service > Settings > "Pause" 또는 "Disable Auto Deploy"
- Vercel: Project > Settings > Git > "Production Branch" 의 deploy hook off

마지막 검증 deploy 가 안정 상태인 채로 시연 종료까지 유지.

## 4. 의존 산출물

- `Procfile` — uvicorn workers=1 강제 (SSE event_queue per-process 단일성 보장, spec-1 §7)
- `railway.toml` — volume mount /data + healthcheck /healthz
- `vercel.json` — SPA rewrite + buildCommand
- `backend/.env.example` (T0-04) — env 매트릭스의 ground truth
