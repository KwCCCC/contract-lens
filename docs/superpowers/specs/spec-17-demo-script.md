# spec-17 시연 매뉴얼 — 행정 처리 진입 카드

## 시연 사전 점검 (T-30)

- backend 동작: `cd backend && uv run uvicorn app.main:app --reload` (포트 8000)
- frontend 동작: `cd frontend && pnpm dev` (포트 5173)
- DB 초기화: `cd backend && uv run alembic upgrade head`
- prebake sample 적재: `cd backend && uv run python -m app.prebake.sample_cli --all`
- Upstage API 키 환경변수 `UPSTAGE_API_KEY` 설정 확인 (분석 파이프라인용)

## 시연 시나리오 (D-Day)

### Step 1 — 진입

- 랜딩에서 "샘플 1 — 근로계약서 (임금체불)" 분석 시작
- 분석 완료 (~30초) → 리포트 화면 진입

### Step 2 — 분석 리포트 확인

- HeroSummary + RiskSummaryLine 확인
- RiskList 의 위험 카드 (red·amber) 확인
- 본문 하단 AdminCTAPanel 확인 — non-green (red/amber) 조항 ≥ 1 일 때 노출
  - 상단: 전/후 토글 바 ("이 계약서, 이미 서명하셨나요?")
  - 추천 본문: 좌측 ink-800 hero (eyebrow + h3 + 가격 + "준비 중" CTA) + 우측 체크리스트 3항목 + 면책 footer
  - 하단: browse 행 ("다른 상황인가요?" + 분기별 링크)

### Step 3 — AdminCTAPanel 인터랙션

- 전/후 토글 `[네 — 계약 후]` 클릭 → 추천 본문 즉시 swap (조항 수정 요청서 5,000원 → 시정 요구 내용증명 9,900원), browse 행도 swap
- browse 행의 "계약 후 처리 보기 →" / "계약 전 처리 보기 →" 클릭 → 토글 반대편으로 전환 (페이지 이동 아님)
- "준비 중" CTA·시나리오 링크 클릭 → 무동작 (비활성, D-14)

## 매트릭스 기대값

| 항목 | 기대 |
|---|---|
| AdminCTAPanel 노출 | non-green 조항 ≥ 1 일 때만 (0건이면 패널 미렌더) |
| 추천 분기 | 계약 전 → 조항 수정 요청서 5,000원 / 계약 후 → 시정 요구 내용증명 9,900원 |
| eyebrow N | non-green 조항 수와 일치 |
| 토글·browse 전환 | 모션 없음 (즉시 swap) |
| "준비 중" 라벨 | IBM Plex Mono, 클릭 무동작 |

## 문제 대응

| 증상 | 원인 후보 | 해결 |
|---|---|---|
| AdminCTAPanel 미노출 | non-green 조항 0건 | red/amber 조항이 있는 sample 사용 확인 |
| 분석 단계에서 실패 | UPSTAGE_API_KEY 미설정 / 401 | env 재확인, 키 회전 |
| 토글 전환 안 됨 | JS 에러 | console 확인 |

## Contrast 베이스라인 (WCAG AA 4.5:1 기준)

| 조합 | 비율 | 통과 |
|---|---|---|
| cta-500 (#0369A1) on white | 5.83:1 | v |
| white on cta-500 | 5.83:1 | v |
| slate-900 (#0f172a) on white | 19.5:1 | v |
| risk-red on white | (spec-11 ratio 표 참조) | v |
| AdminCTAPanel hero: white on ink-800 (#15203A) | 15.8:1 | v |

DevTools → Lighthouse → Accessibility 로 시연 직전 1회 자동 검증 권장.
