# spec-17 시연 매뉴얼 — 행정 진정 패키지

## 시연 사전 점검 (T-30)

- backend 동작: `cd backend && uv run uvicorn app.main:app --reload` (포트 8000)
- frontend 동작: `cd frontend && pnpm dev` (포트 5173)
- DB 초기화: `cd backend && uv run alembic upgrade head`
- prebake sample 적재: `cd backend && uv run python -m app.prebake.sample_cli --all`
- Upstage API 키 환경변수 `UPSTAGE_API_KEY` 설정 확인
- prefers-reduced-motion 검증: 브라우저 DevTools → Rendering → Emulate CSS media feature 'prefers-reduced-motion: reduce' on → 챗봇 메시지 entrance animation / float 풍선 / progress fill transition 가 비활성되는지 시각 확인

## 시연 시나리오 (D-Day)

### Step 1 — 진입

- 랜딩에서 "샘플 1 — 근로계약서 (임금체불)" 분석 시작
- 분석 완료 (~30초) → 리포트 화면 진입

### Step 2 — 분석 리포트 확인

- HeroSummary + RiskSummaryLine 확인
- RiskList 의 위험 카드 (red·amber) 확인
- 우하단 잠긴 ChatbotBubble + "법률 도우미 잠금" 풍선 확인
- 본문 하단 AdminCTAPanel ("임금체불 의심 N 건 — 고용노동부 진정 도움 패키지" + 9,900원 + 패키지 받기) 확인

### Step 3 — 결제 (dummy)

- AdminCTAPanel 의 "패키지 받기" 클릭 → PaymentModal 열림
- 또는 우하단 잠긴 ChatbotBubble 클릭 → 동일 PaymentModal
- "패키지 받기 · 9,900원" 클릭 → POST /api/v1/packages/orders dummy → /package?token=... 라우트 이동

### Step 4 — 패키지 페이지

- 페이지 진입 = "임금체불 — 고용노동부 진정 4 단계" 헤더
- 좌측: PackageSteps 4 단계 카드 (step1 펼침 / 나머지 닫힘)
- 우측: ChatbotPanel (sticky sidebar)
- 페이지 상단: 진행률 bar (초기 0%)

### Step 5 — 챗봇 능동 발화

- 페이지 마운트 직후 welcome 메시지 1회 자동 출현
- "안녕하세요. 임금체불 진정 도우미입니다. 일반적으로 진정 절차에서 다음 자료가 필요합니다..."
- step1 영역이 뷰포트 중앙일 때 Step 1 컨텍스트 자동 발화 (1 회)

### Step 6 — 챗봇 사용자 질문

- "근로기준법 §36 이 뭔가요?" 입력 → 보내기
- SOLAR 응답 + 출처 chip + disclaimer 표시
- 카운터 1/50 갱신

### Step 7 — 양식 다운로드 + 체크리스트

- step1 의 "내용증명 표준 양식 (.hwp / .pdf)" chip 클릭 → 다운로드
- step1 첫 체크박스 클릭 → 체크 + localStorage 저장 + 진행률 bar 갱신

### Step 8 — step3 펼침

- "고용노동부 진정 접수" details 클릭 → 펼침 + 진정서 양식 chip 노출
- 클릭 시 Step 3 컨텍스트 챗봇 발화 (1 회)

## 매트릭스 기대값

| 항목 | 기대 |
|---|---|
| 챗봇 응답 latency | 2~5 초 |
| Solar Pro 3 model | solar-pro2 (codebase default) |
| 출처 chip | 응답마다 1개 이상 |
| disclaimer footer | 모든 bot 메시지에 노출 |
| 진행률 % | 체크 항목 / 전체 항목 × 100 |
| 카운터 | 1 메시지 = +1 |
| 데모 토큰 만료 | 24h |

## 문제 대응

| 증상 | 원인 후보 | 해결 |
|---|---|---|
| 챗봇 응답 없음 | UPSTAGE_API_KEY 미설정 / 401 | env 재확인, 키 회전 |
| 한도 도달 (429) | cost_events 누적 50건 | 데모 환경 cost_events DELETE 또는 새 토큰 발급 |
| 결제 모달 후 라우트 미이동 | POST orders 실패 | network tab → 응답 코드 확인 |
| 양식 다운로드 안 됨 | public/forms 파일 미존재 | `ls frontend/public/forms` 확인 |
| AdminCTAPanel 미노출 | 체불 dimension 0건 | sample 1 사용 확인 (wage_weekly_rest / severance_pay) |

## 백업 (Upstage 장애 시)

- chatbot endpoint 의 mock 응답 모드: `CHATBOT_MOCK=1` env 추가 (현 미구현, plan)
- 또는 시연 전 fixture 응답 캐싱

## 시연 후

- cost_events 테이블 row count, package_tokens row count 확인
- `cd backend && uv run python -c "from sqlmodel import Session, select; from app.db import engine; from app.models.cost_event import CostEvent; from app.models.package_token import PackageToken; s = Session(engine); print('cost:', s.exec(select(CostEvent).where(CostEvent.stage=='chatbot')).all()); print('pkg:', s.exec(select(PackageToken)).all())"`

## Contrast 베이스라인 (WCAG AA 4.5:1 기준)

| 조합 | 비율 | 통과 |
|---|---|---|
| cta-500 (#0369A1) on white | 5.83:1 | v |
| white on cta-500 | 5.83:1 | v |
| slate-900 (#0f172a) on white | 19.5:1 | v |
| risk-red on white | (spec-11 ratio 표 참조) | v |

DevTools → Lighthouse → Accessibility 로 시연 직전 1회 자동 검증 권장.
