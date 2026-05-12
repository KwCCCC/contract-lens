# Spec 1 — System Architecture & Deployment

계약돋보기 (Contract Magnifier) — 한국 근로계약서 분석 서비스.
연고전 AI 해커톤 Business Track, 제출 2026-05-13.

---

## 1. 컴포넌트 다이어그램

```
                                  [Vercel]                          [Railway / Fly.io]
                                  ┌──────────┐                       ┌──────────────┐
[Browser] ──multipart upload────> │ Frontend │ ──HTTP/JSON────────>  │   FastAPI    │
   │                              │ (Vite +  │ <─────report JSON──── │   backend    │
   │                              │  React   │                       │              │
   │                              │  + TW)   │                       └──────────────┘
   │                              └──────────┘                          │       │
   │                                                                    │       │
   │                                                                    ▼       ▼
   │                                                            ┌──────────┐ ┌────────────────┐
   │                                                            │ SQLite   │ │ Upstage API    │
   │                                                            │  cm.db   │ │ - Doc Parse    │
   │                                                            │ (file)   │ │ - Info Extract │
   │                                                            └──────────┘ │ - Solar Pro 3  │
   │                                                                         └────────────────┘
```

- **Frontend**: SPA 단일 페이지 (업로드 / 진행 / 리포트). 라우팅 최소. `demo/index.html` 시안의 구조 유지.
- **Backend**: FastAPI + Pydantic + SQLAlchemy. Python 3.11.
- **DB**: SQLite 단일 파일 `data/cm.db`. 컨테이너 볼륨 또는 ephemeral (해커톤 데모 한도 내 데이터 손실 허용).
- **Upstage API**: 외부 의존, 3 종 모두 실호출.
- **원본 PDF는 디스크에 저장하지 않음** — Document Parse 호출 직후 in-memory에서 폐기, 마스킹된 텍스트만 DB에 적재.

---

## 2. Tier 1 / Tier 2 데이터 흐름

**캐시 키 정책**: `cache_key = sha256(upload_bytes)`. 같은 PDF 재업로드 시 Tier 1 hit.

### Tier 1 (cache hit, ~100ms)

```
1. POST /api/analyze (multipart PDF)
2. backend: sha256(bytes) 계산
3. SELECT * FROM cache_entries WHERE cache_key = ?
4. HIT → reports.id 로 redirect / 즉시 report JSON 반환
```

### Tier 2 (cache miss, ~30~60s)

```
1. POST /api/analyze (multipart PDF) → cache miss
2. PII 마스킹 (regex: 주민번호/계좌/연락처/이름 일부)
3. Upstage Document Parse (~10~30s) → 구조 보존 텍스트 + 표/도장 영역
4. Upstage Information Extract (~5~15s, 사전 정의 근로계약 스키마)
   - 정형 필드: 임금/근로시간/휴게/연차/시용/계약기간
   - 조항 리스트: { article_no, clause_text, bbox, page_no }
5. 토픽 분류 (Solar Pro 3 호출, 조항 → topic_code)
6. 각 조항별:
   - 표준 매칭: topic_code 기반 standard_clauses 조인
   - 통계 매칭: industry_stats_cache 조회
   - 판례 매칭: topic_precedent_map 조회
7. Solar Pro 3 1회 호출로 위험 평가 + 자연어 비교 설명 생성 (JSON mode)
8. 결과 JSON → cache_entries 적재 + reports 테이블 insert
9. report JSON 반환
```

**진행 표시 (UX)**: 백엔드는 동기 응답. 프론트는 업로드 직후 progress UI (단계별 estimated time 표시). 향후 SSE/WebSocket 확장 가능.

**병렬 호출**: Information Extract 와 토픽 분류는 Document Parse 결과 의존. 직렬 처리. 표준/통계/판례 매칭만 Python 내부에서 병렬 가능 (대부분 단순 DB 조회라 직렬도 ms 수준).

---

## 3. 외부 의존성 + 실패 모드

| 의존성 | 정상 latency | 실패 모드 | 대응 |
|---|---|---|---|
| Upstage Document Parse | 10~30s (5~10p PDF) | HTTP 5xx / timeout | 1회 retry (5s 후), 실패 시 사용자에 "분석 실패, 다른 PDF 시도" 에러 |
| Upstage Information Extract | 5~15s | HTTP 5xx / 스키마 mismatch | 1회 retry. 스키마 mismatch 시 raw 조항 리스트만 반환 (해당 조항 위험도 unknown 표시) |
| Upstage Solar Pro 3 (JSON mode) | 10~20s | JSON 파싱 실패 / timeout | 1회 retry. 재파싱 실패 시 rule-only 매칭만 (Solar 자연어 설명 제외, 위험도는 표시) |
| SQLite | <10ms | 파일 손상 | 시드 스크립트 1분 재실행으로 복구 |
| 발표장 Wi-Fi | - | 외부 호출 전체 실패 | Tier 1 prebake 3~5건만으로 데모 진행 가능 |

**원본 PDF 폐기 정책**: 분석 완료 또는 실패 어느 경우든 in-memory bytes 명시 폐기 (`del raw_bytes`). 캐시에는 *sha256 키 + 결과 JSON* 만 저장, 원본 X.

---

## 4. 배포 타겟 + 환경변수

### Backend — Railway (권장) 또는 Fly.io

- Railway 권장 이유: 가입·배포 ~5분, $5/월 free credit, Dockerfile 또는 Procfile 자동 감지
- 빌드: `Dockerfile` (python:3.11-slim + uv 또는 pip)
- 영속 저장소: Railway Volume 1GB (SQLite 파일 위치)
- Health check: `GET /healthz` → 200 OK

### Frontend — Vercel

- Vite 프로젝트 `pnpm create vite` → React + TS
- 환경변수: `VITE_API_BASE_URL`
- 배포: GitHub 연결 → main push 자동 빌드

### 환경변수 (Backend)

```
UPSTAGE_API_KEY              # 시크릿, Upstage Console 에서 발급
DATABASE_URL                 # sqlite:///data/cm.db
CORS_ORIGINS                 # https://<frontend>.vercel.app,http://localhost:5173
LOG_LEVEL                    # INFO (운영), DEBUG (개발)
SAMPLE_PREBAKE_ON_BOOT       # true (배포 직후 1회), false (이후)
MAX_UPLOAD_MB                # 10
```

### 환경변수 (Frontend)

```
VITE_API_BASE_URL            # https://<backend>.railway.app
```

### 시드 스크립트

- `scripts/seed_reference.py` — 표준 / 법령 / 판례 / 토픽 적재 (도메인 spec 채워지면 데이터 채움)
- `scripts/prebake_samples.py` — 시연 샘플 PDF 3건을 실제 Upstage 호출 → 결과 캐시 적재
- 운영 부팅 시 `SAMPLE_PREBAKE_ON_BOOT=true` 면 `scripts/prebake_samples.py` 1회 실행

---

## 5. Upstage rate limit · 비용 한도

**호출당 비용 추정** (Upstage 공식 단가 확인 후 spec 갱신 필요)

| API | 단위 | 추정 단가 | 5p 근로계약서 1회 |
|---|---|---|---|
| Document Parse | 페이지 | $0.01~0.02 | $0.05~0.10 |
| Information Extract | 호출 | $0.01~0.03 | $0.02 |
| Solar Pro 3 (JSON 비교) | 1K tokens (in+out 합산 추정 ~5K) | - | $0.02~0.05 |
| 합계 | - | - | **~$0.10~0.20/회** |

**해커톤 비용 한도** (개인 카드 가정, 해커톤 크레딧 별도 적용 시 0):
- Tier 1 prebake 5건 = ~$1
- 데모일 라이브 분석 ~50건 = ~$10
- 총 ~$15 한도, 비상시 $30 까지 허용

**Rate limit 가정** (Upstage 문서 확인 필요):
- 분당 ~10 req
- 동시 호출 1 (시연 시 1명씩 순차)

**비용 가드레일**:
- 일일 호출 카운트 로깅 (`logs/upstage_usage.log`)
- 50회 / 일 초과 시 신규 분석 요청 거부 + 안내 메시지
- 환경변수 `DAILY_CALL_LIMIT` (기본 50)

---

## 의존 spec

- **다음**: `spec-2-data-and-cache.md` (DB 스키마 + 캐시 entry 정의)
- 도메인 데이터 시드 (`spec-5-domain-knowledge.md`) 는 별도 팀원 작업 후 합류
