# 로컬 시연 운영 절차

발표자 노트북에서 backend + frontend 를 가동해 화면 공유로 시연하는 절차. 청중에게 URL 직접 노출하지 않음.

---

## 1. 사전 환경

- macOS / Linux + Python 3.12 + pnpm
- `backend/.env`:
  - `UPSTAGE_API_KEY` — Upstage console 발급 키
  - `ADMIN_TOKEN` — 임의값 (예: `upstage`)
- `frontend/.env`:
  - `VITE_API_BASE=http://localhost:8000`

---

## 2. 시연 직전 (T-30분)

### 2.1 backend 가동

```bash
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

확인: `curl http://127.0.0.1:8000/healthz` → `{"status":"ok"}`

### 2.2 frontend 가동

```bash
cd frontend
pnpm dev
```

확인: 브라우저 `http://localhost:5173/` 접속 시 landing 정상 표시.

### 2.3 (선택) DB clean

신선한 cost dashboard 표시를 원할 경우:

```bash
sqlite3 data/contract.db "DELETE FROM cost_events; DELETE FROM cache_entries; DELETE FROM reports; DELETE FROM jobs;"
```

clean 후 첫 분석은 Tier 1 cache 가 비어 있어 Solar 실호출 발생.

### 2.4 sample PDF 빌드 확인

```bash
ls backend/seed/sample_pdfs/
# sample-1-normal.pdf, sample-2-warn.pdf, sample-3-violation.pdf, sample-4-live.pdf 4건
```

없으면:

```bash
cd backend && uv run python -m scripts.build_samples --build
```

---

## 3. 시연 시나리오

### 3.1 Tier 1 (cache hit, 즉시 응답) — sample-1/2/3

1. landing 의 `SampleCard` 클릭 (예: sample-1-normal)
2. `/analyze/{job_id}` 진입 → 가짜 진행 bar 15초 동안 9 stage 표시 (`useTierOneFakeStream`)
3. 자동 redirect → `/report/{report_id}` 렌더링

cache 가 비어 있으면 자동으로 Tier 2 흐름으로 전환됨.

### 3.2 Tier 2 (라이브 SSE) — sample-4-live

1. landing 의 "계약서 올려보기" 버튼 클릭 → UploadModal
2. `backend/seed/sample_pdfs/sample-4-live.pdf` 선택 + 동의 체크 → "분석 시작"
3. `/analyze/{job_id}` 진입 → 실제 SSE 9 stage 진행 (30초 내외)
4. done → opt-in modal → "저장하고 보기" → `/report/{report_id}`

### 3.3 admin dashboard

1. `http://localhost:5173/admin` 접속
2. 401 가드 → `X-Admin-Token` 입력 prompt → backend `ADMIN_TOKEN` 값 입력
3. health-snapshot dashboard:
   - KPI: 가동 시간 / 진행 중 / 완료 / 누적 비용 / 분석당 평균 비용
   - DonutChart: Upstage 4 API 비용 분포
   - PerApiStatsTable: API · stage 별 호출 횟수 / 평균 latency / 토큰 / 비용
   - RecentErrors: 5분 window 내 실패 job

---

## 4. 시연 매트릭스 (Tier 2 라이브 호출 시 기대값)

| Sample | level | red | amber | green | score | 1회 호출 비용 |
|---|---|---|---|---|---|---|
| sample-1-normal | low | 0 | 0 | 8 | 0 | ~$0.05 |
| sample-2-warn | high | 0 | 7 | 1 | 7 | ~$0.05 |
| sample-3-violation | high | 4 | 4 | 7 | 16 | ~$0.05 |
| sample-4-live | high | 0~3 | 5~8 | 1~4 | 변동 | ~$0.05 |

비용은 Upstage 공식 단가 (Parse $0.01/page, Extract $0.04/page, Classify $0.004, Solar in $0.15/1M, Solar out $0.6/1M) 기준.

---

## 5. 문제 대응

### 분석 도중 오류 화면

1. backend 로그 (`/private/tmp/backend.log` 또는 콘솔) traceback 확인
2. 옛 실패 job 의 URL 에 머무는 경우 = SSE replay 가 옛 error event 재방송. landing 으로 돌아가 새로 업로드
3. Solar 응답 schema mismatch = `finish_reason=length` 짤림 가능성. `pricing.py`/`comparison.py` 의 `max_tokens` 확인

### 429 Rate limit

4 client (parse/chat/extract/classify) 가 `MAX_ATTEMPTS=4`, backoff 2/4/8s 로 자동 재시도. 4회 모두 실패 시 사용자에게 표시.

### opt-in modal 후 진행 안 됨

- 410 Gone: opt_in_store TTL (30분) 만료. landing 으로 돌아가 재업로드
- 500 + CORS: backend log 확인. cache_entries FK 위반 또는 미지의 Solar 응답 케이스

### frontend 가 `undefined/api/...` 호출

- `frontend/.env` 의 `VITE_API_BASE=http://localhost:8000` 확인
- frontend dev server 재시작 (`Ctrl+C` 후 `pnpm dev`)

### backend port 점유

```bash
lsof -iTCP:8000 -sTCP:LISTEN -t | xargs kill -TERM
```

---

## 6. 정상 종료

발표 후:

```bash
# backend 종료
lsof -iTCP:8000 -sTCP:LISTEN -t | xargs kill -TERM

# frontend 종료
lsof -iTCP:5173 -sTCP:LISTEN -t | xargs kill -TERM
```

상태 영속 (sqlite + chroma) 은 `data/` 디렉토리. 다음 시연을 위해 보존하거나, fresh dashboard 원하면 4.3 절차로 clean.
