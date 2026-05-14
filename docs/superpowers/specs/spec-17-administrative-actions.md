# spec-17 — 행정 처리 도움 패키지

분석 리포트에서 발견된 위험을 사용자가 직접 행정 처리로 해결할 수 있도록, 계약 서명 전/후로 나뉜 5 시나리오의 표준 양식·절차 안내를 제공한다. 문서는 AI 가 직접 작성하지 않고, 사용자가 빈칸을 채우면 AI 가 표준 양식·구조에 맞게 자동 정리한다. 변호사 추천 UI 는 전면 폐기되며 본 기능이 그 자리를 대체한다.

- **행정 처리 5 시나리오**: 계약 전 (수정 요구 / 협상 도움 / 신고) · 계약 후 (조항 무효 주장 / 재협상) — §2.1
- **수익 모델**: B2C 직접결제 (Freemium) — 분석은 무료, 시나리오별 차등 가격 (무료 ~ 9,900원)
- **문서 생성 방식**: 빈칸 채우기 → AI 표준 양식 자동 정리. AI 직접 작성·문서 종류 선택 금지 (변호사법 §109 / 행정사법 §35 / 공인노무사법 §27 회피)
- **Upstage 라인**: Solar Pro 3 만 사용. IE / Document Parse / Embed 의 추가 호출은 향후 확장
- **법적 안전 라인**: 양식·절차 안내 + 일반 법률 지식 전달만 제공, 사안 적용·평가·예측 거절. 챗봇은 부가 도구로 두되 유료 구성품으로 명시하지 않음

의존: spec-9 (위험 dimension), spec-10 (api-contract), spec-11 (design-system), spec-12 (frontend-architecture), spec-13 (ui-interactions), spec-14 (observability), spec-15 (domain-knowledge)
영향 (sync 필요): spec-9 / spec-10 / spec-12 / spec-13 / spec-15 (변호사 UI 폐기), spec-7 (SOLAR 추가 호출 패턴), spec-14 (챗봇 비용·관찰)

---

## §1 Decision log

| # | 결정 | 채택 안 |
|---|---|---|
| D-1 | 수익 모델 | Freemium 단계별 결제 — 분석 무료 + 행정 처리 시나리오 유료 |
| D-2 | 기능 범위 | 행정 처리 5 시나리오 (계약 전 3 / 계약 후 2). 단일 임금체불 케이스에서 확장 |
| D-3 | 가격 | 시나리오별 차등 — 조항 수정 요청서 5,000원 / 시정 요구 내용증명·재협상 9,900원 / 협상 도움·신고 무료 |
| D-4 | 진입점 = AdminCTAPanel | 옵션 1 — 리포트 추천 + 전/후 토글 분기 + browse 행. 옵션 2 (5 시나리오 평면 메뉴) / 옵션 3 (단일 추천) 미채택 |
| D-5 | 결제 후 세부 페이지 | 5 시나리오 구조 재설계 미정 — 현 구현 (단일 임금체불 4단계 PackagePage) 유지. §13 |
| D-6 | SOLAR 챗봇 성격 | Q&A 도우미 (일반 법률 지식 + 출처). 자동 작성 미채택. 유료 구성품으로 명시하지 않음 |
| D-7 | 챗봇 능동 발화 | A+B 절충 — 진입 환영 1회 + 단계 카드 선택 시 컨텍스트 1회 |
| D-8 | 챗봇 노출 범위 | κ — 분석 리포트에서 잠긴 bubble, 클릭 시 결제 모달 |
| D-9 | 챗봇 한도 | 패키지 1건당 50 메시지. 데모는 무제한 |
| D-10 | Upstage 라인 | Solar Pro 3 only. IE/Parse/Embed 추가 호출은 향후 확장 |
| D-11 | 변호사 추천 UI | 전면 폐기. 본 기능이 대체 |
| D-12 | 향후 확장 후보 | B (IE 헤더 자동 채움) / D (증빙 PDF 패키징) / E (사례 RAG) |
| D-13 | 문서 생성 방식 | 빈칸 채우기 → AI 표준 양식 자동 정리. AI 직접 작성·문서 종류 선택 금지 |
| D-14 | 카드 CTA·시나리오 링크 | "준비 중" 비활성 — 세부 페이지가 5 시나리오 구조로 재설계되기 전까지. 토글·browse 분기 전환만 인터랙티브 |
| D-15 | AdminCTAPanel 노출 룰 | non-green (red/amber) 조항 ≥ 1. 체불 dimension 한정 룰 폐기 — 5 시나리오가 전체 위험에 걸림 |
| D-16 | 카드 추천 분기 | 분기별 고정 추천 1개 (계약 전 → 조항 수정 요청서, 계약 후 → 시정 요구 내용증명). dimension 별 세분 라우팅은 세부 페이지 재설계로 위임 |

---

## §2 기능 범위

### §2.1 행정 처리 5 시나리오

계약서에서 발견된 위험을, 계약 서명 전/후로 나뉜 5 시나리오로 처리한다. 각 시나리오의 산출 문서는 빈칸 채우기 → AI 표준 양식 자동 정리 방식으로 만든다 (D-13).

| ID | 분기 | 시나리오 | 산출 문서 | 가격 |
|---|---|---|---|---|
| `pre-amend` | 계약 전 | 수정 요구 | 조항 수정 요청서 / 협상 레터 | 5,000원 |
| `pre-negotiate` | 계약 전 | 협상 도움 | 표준 조항 제안 가이드 | 무료 |
| `pre-report` | 계약 전 | 신고 | 계약서 미교부·표준 미준수 신고서 | 무료 |
| `post-void` | 계약 후 | 조항 무효 주장 | 시정 요구 내용증명 | 9,900원 |
| `post-renegotiate` | 계약 후 | 재협상 | 변경 합의서 / 부속합의서 | 9,900원 |

진입 카드 (§3) 는 5 시나리오 전부를 노출한다 — 계약 전/후 분기별 추천 1개를 hero 로, 나머지를 browse 로. 각 시나리오의 세부 페이지 (빈칸 입력 → 문서 생성) 는 §13 으로 위임된 상태이며, 그동안 카드의 모든 시나리오 진입은 "준비 중" 으로 노출된다 (D-14).

### §2.2 패키지 외부 (무료 leg)

- 분석 리포트 화면 자체는 무료 (기존 모델 유지)
- 챗봇 bubble 은 분석 리포트에서 *잠긴 상태* 로 노출 (호기심 + 결제 유도)

### §2.3 명시적 비기능

- AI 의 문서 본문 자동 작성 (Drafter) — 행정사법 §35 위반 위험으로 미채택. 본문·문구는 사용자 입력
- AI 의 문서 종류 선택·법률 판단 — 변호사법 §109 위반 위험으로 미채택
- 사례 RAG (노동위 결정문 인용) — 향후 확장 (E)
- 행정사·노무사 매칭 송출 — 알선 라인 회피로 미채택
- 변호사 추천·송출 — D-11 로 폐기

채택된 문서 생성 방식은 D-13 — 사용자가 빈칸을 채우면 AI 는 그 입력을 표준 양식·구조에 맞게 정리만 한다 (작성·선택 아님).

---

## §3 진입점 — AdminCTAPanel (옵션 1)

리포트 하단의 진입 카드. 5 시나리오 중 계약 전/후 분기별 추천 1개를 hero 로, 나머지를 browse 로 노출한다. mock: `_mockup-spec-17-card-final.html`

### §3.1 위치

ReportLayout 오른쪽 article 컬럼, RiskList 펼침 영역 직후 (LawyerCTAPanel 자리 그대로).

### §3.2 노출 룰

- `report.clauses` 에 non-green (red 또는 amber) 조항이 1건 이상 → 카드 표시
- 0건이면 `return null` — 패널 자체가 사라짐
- 체불 dimension 한정 룰 (`LABOR_WAGE_DIMENSIONS`) 폐기. 5 시나리오는 위약금·해고·경업금지 등 전체 위험에 걸리므로 일반화

### §3.3 카드 구조

단일 border 컨테이너 (`rounded-[14px]`, slate-200 border, 기존 shadow) 안에 3 영역 세로 스택:

1. **전/후 토글 바** — 상단, ink-50 배경, 하단 border
   - 라벨 "이 계약서, 이미 서명하셨나요?" + 힌트 "서명 전/후에 따라 할 수 있는 행정 처리가 달라집니다"
   - 토글 `[아직 — 계약 전]` / `[네 — 계약 후]`. 기본값 = 계약 전
   - 선택 상태 = 컴포넌트 로컬 state (서버·localStorage 저장 안 함)
   - 전환 시 추천 본문 + browse 행 즉시 swap

2. **추천 시나리오 본문** — 2-col grid (`300px 1fr`)
   - 좌측 hero: 현재 구현된 `AdminCTAPanel.tsx` 시각 그대로 — ink-800 + speckle noise 배경, corner cut·reco-tag 없음. 세로 스택 lede(eyebrow + h3) → hairline divider → 가격 → CTA. 가격+CTA 는 `margin-top: auto` 로 hero 하단 고정
   - 우측: intro 단락 + 체크리스트 3항목 + 면책 footer + 법령 badge
   - CTA = "준비 중" (D-14) — 흰 버튼 형태 유지하되 비활성 (opacity 낮춤 + IBM Plex Mono "준비 중" 라벨, 클릭 무동작)

3. **browse 행** — 하단, slate-50 배경, 상단 border
   - "다른 상황인가요?" 라벨 + 분기별 링크
   - 계약 전: `협상 포인트만 보기 (무료)` · `계약서 미교부 신고 (무료)` · `계약 후 처리 보기 →`
   - 계약 후: `변경 합의서·부속합의서` · `계약 전 처리 보기 →`
   - "계약 전/후 처리 보기 →" = 토글을 반대편으로 전환 (페이지 이동 아님). 활성
   - 협상·신고·재협상 링크 = "준비 중" muted pill, 클릭 무동작

### §3.4 추천 시나리오 분기 콘텐츠

| 분기 | 추천 시나리오 | 가격 | eyebrow 템플릿 | h3 |
|---|---|---|---|---|
| 계약 전 | 조항 수정 요청서 | 5,000원 | "위험 조항 N건을 회사에 알리고 싶다면" | 조항 수정 요청서 만들기 |
| 계약 후 | 시정 요구 내용증명 | 9,900원 | "위험 조항 N건의 시정을 요구한다면" | 시정 요구 내용증명 만들기 |

- N = non-green 조항 수
- 우측 체크리스트 3항목 (문서 생성 방식 D-13 반영):
  1. "위험 N건이 빈칸에 미리 채워진 초안" (계약 전 → 요청서 / 계약 후 → 내용증명)
  2. "내가 빈칸을 채우면 표준 양식으로 자동 정리"
  3. "완성본 .hwp / .pdf 다운로드"
- 챗봇은 체크리스트에 넣지 않음 — 유료 구성품 명시 회피 (법적 안전 라인)
- 면책 footer: "표준 양식과 절차 안내만 제공합니다. 문서 본문 자동 작성·대행은 하지 않으며, 빈칸은 사용자가 직접 채웁니다." + `행정사법 §35` `변호사법 §109` badge

### §3.5 시각 명세

- 좌측 hero = 현재 구현 `AdminCTAPanel.tsx` 토큰 그대로: `padding: 26px`, `gap: 22px`, ink-800 (#15203A) + 6px speckle noise, amber accent (`#F59E0B` / `#D97706`, 컴포넌트 스코프), 가격 `text-[32px] tabular-nums`, eyebrow `text-[13px]`, h3 `text-[20px] font-extrabold`
- corner cut · "NEXT STEP" reco-tag 없음 (폴리쉬 단계에서 제거 완료된 상태)
- 토글·browse·"준비 중" 라벨 = IBM Plex Mono `text-[8.5-12px]`
- 토글 전환·"준비 중" 상태는 모션 없음 (즉시 전환)

### §3.6 컴포넌트 / 데이터

- `AdminCTAPanel.tsx` 리라이트. props = `{ report }` 만 — `onOpenPayment` 제거 (CTA 준비 중)
- `scenarios.ts` 신규 — 5 시나리오 메타 상수 (id, 분기, 이름, 산출 문서, 가격, eyebrow 템플릿, 체크리스트). 카드는 추천 2개 + browse 표시. 세부 페이지 재설계 phase 에서 재사용
- `dimensions.ts` — 체불 한정 함수 (`hasLaborWageRisk` / `countLaborWageRisks` / `LABOR_WAGE_DIMENSIONS`) 를 non-green 조항 전체 대상 `hasContractRisk` / `countContractRisks` 로 교체 (AdminCTAPanel · `dimensions.test.ts` 외 사용처 없음 — 함께 갱신)
- `ReportLayout.tsx` — `<AdminCTAPanel>` 호출부에서 `onOpenPayment` prop 제거. `usePaymentModal` / `PaymentModal` 은 ChatbotBubble 잠금 흐름에서 계속 사용하므로 유지

---

## §4 결제 후 콘텐츠 페이지

### §4.1 표현 = α 단일 페이지

4 단계 모두 한 페이지에 펼침. 사용자는 페이지를 북마크해두고 단계별로 진행하며 체크.

근거:
- α 패키지가 1-shot 결제 = 사용자별 *서버 진행 상태* 가 없음. 단일 페이지가 자연
- wizard 는 후속 step 도달 전 정보 미노출, timeline 은 챗봇 sidebar 와 3-column 충돌
- 모바일에서도 자연 스크롤로 동작

mock 참조: `_mockup-spec-17-active-chatbot.html` 의 α 안.

### §4.2 4 단계 콘텐츠

| Step | 제목 | 소요 | 핵심 콘텐츠 |
|---|---|---|---|
| 1 | 내용증명 발송 | 1~2일 | 표준 양식 .hwp/.pdf · 작성 가이드 예시문 · 우체국 발송 체크리스트 |
| 2 | 사업주 응답 대기 | 7~14일 | 응답 시나리오 분기 (지급·일부·거절·무응답) |
| 3 | 고용노동부 진정 접수 | 1~2일 | 진정서 양식 .hwp/.pdf · 관할 노동청 안내 · 노동포털 링크 · 첨부 자료 체크리스트 |
| 4 | 근로감독관 조사·처분 | ~25일 | 출석 자료 준비 · 처분 종류 안내 · 간이대지급금 안내 (필요 시) |

### §4.3 진행 상태 저장

- 사용자별 체크 상태 = localStorage 만 (anon 모델, 서버 저장 X)
- 키: `spec17.progress.<package_id>.<step>.<item>`
- 페이지 재진입 시 복원

### §4.4 푸터 disclaimer

페이지 하단 고정 1 줄:
> 본 패키지는 양식과 절차 안내만 제공합니다. 진정서 본문 자동 작성·대행은 제공하지 않으며 법률 판단을 내리지 않습니다 (행정사법 §35 / 변호사법 §109 / 공인노무사법 §27).

---

## §5 SOLAR Q&A 도우미

### §5.1 가드레일 — 답변 분류 표

| 분류 | 질문 예시 | 응답 정책 |
|---|---|---|
| A. 일반 법률 지식 | "근로기준법 §36 이 뭔가요?" | 답함 + 출처 |
| B. 절차·작성 도움 | "내용증명에 보통 어떤 항목이 들어가나요?" | 답함 + 출처 |
| C. 사안 적용 (회색) | "제 경우 30만 원이 체불인가요?" | 거절 + 일반화 응답 redirect ("일반적으로 §36 은…") |
| D. 법률 판단·전략 | "제가 이길 가능성?" / "이거 위법?" | 명시 거절 |
| E. PII 노출 입력 | 주민번호·계좌번호 등 입력 | 마스킹 후 응답 (spec-5 룰), 응답에 PII 미포함 |
| F. 범위 외 | 잡담 / 식당 추천 등 | 거절 |

### §5.2 시스템 프롬프트 — 8 룰

```
당신은 한국 노동 법률 정보 도우미입니다. 다음 규칙을 절대 지키세요:

1. 일반 법률 지식·절차 안내만 제공. 사용자 개별 사안에 대한 법적 평가·자문·승소 예측 금지.
2. 모든 응답은 출처 (조문 번호 / 표준 안내 / 정부 사이트 URL) 를 명시.
3. 사용자 사실관계 입력이 와도 "당신의 경우" 라고 적용하지 않음. 일반론으로 답변.
4. 변호사 자격이 없음을 응답마다 footer 한 줄로 명시.
5. 본 패키지 범위 (임금체불 진정 절차) 외 질문은 거절.
6. PII (주민번호, 계좌번호, 전화번호) 가 사용자 입력에 포함되면 응답에 노출 금지.
7. 일반 절차상 필요한 자료·단계·주의점은 사용자 질문이 없어도 능동적으로 권유 가능.
8. 권유·조언 시 항상 "일반적으로 / 표준적으로 / 통상" 으로 시작. "당신의 경우" / "귀하는" 같은 사안 적용 표현 금지.
```

### §5.3 출처 표시 패턴

- 응답 본문 안에 인라인 `[출처: 근거]`
- 응답 푸터에 disclaimer 한 줄 ("본 응답은 일반 법률 정보이며 개별 사안에 대한 법률 자문이 아닙니다")
- 출처 풀은 도메인 자료 (spec-15) 의 정형 자료에서 선별. plan 단계에서 출처 마스터 리스트 확정

### §5.4 능동 발화 — A+B 절충

| 모드 | 트리거 | 횟수 | 내용 예시 |
|---|---|---|---|
| A. 진입 환영 | 결제 후 페이지 열림 | 1회 | "일반적으로 임금체불 진정에 다음 자료가 필요합니다: 근로계약서·급여명세·통장 내역·내용증명 영수증 [출처: 고용노동부]" |
| B. 단계 컨텍스트 | 단계 영역이 뷰포트 중앙에 들어왔을 때 (IntersectionObserver) — 클릭·스크롤 모두 동일 트리거로 흡수. Step 2 처럼 사용자 액션이 없는 단계도 동일 룰로 발화 | 단계당 1회 (세션 내 중복 발화 차단) | "Step 1 컨텍스트 — 내용증명은 통상 회신 기한 7~14일을 두고 3부 발송 (발송용·보관용·증빙용) 합니다 [출처: 우정사업본부]" |

룰 7 (능동 권유 허용) 와 룰 8 (일반화 표현 강제) 가 양립할 수 있도록, 능동 발화 본문은 항상 "일반적으로 / 통상" 으로 시작하는 템플릿을 시스템 프롬프트에 강제.

### §5.5 한도

- 패키지당 50 메시지 (입력 + 응답 각 1로 카운트)
- 카운터 표시: 챗봇 헤더에 "47 / 50" 같은 형식
- 한도 도달 시: 입력창 비활성 + "한도 도달. 재구매 또는 다음 패키지에서 이용 가능" 안내
- 데모 모드 (env: `CHATBOT_UNLIMITED=true`): 한도 무시
- 카운터 저장: localStorage + 패키지 id 매핑. 재진입 시 서버 검증 (spec-14 의 cost_events 누적 합계로 한도 재계산)

### §5.6 노출 범위 — κ

| 화면 | bubble 상태 | 클릭 동작 |
|---|---|---|
| 분석 리포트 (무료) | 잠긴 회색 bubble + 자물쇠 아이콘 + "법률 도우미 잠금" 풍선 1개 | 결제 모달 ("패키지 결제 시 사용 가능") |
| 결제 후 페이지 | 우측 sidebar 펼친 상태로 자동 노출 (320px) + 능동 발화 A+B 즉시 발생 | (이미 펼친 상태) |

mock 참조: `_mockup-spec-17-chatbot-exposure.html` 의 κ 안 + `_mockup-spec-17-active-chatbot.html` 의 α 패널.

---

## §6 변호사 추천 UI 폐기

D-11 로 변호사 추천 UI 전면 폐기. 본 spec 의 AdminCTAPanel 이 그 자리를 대체. 영향 항목:

| spec / 위치 | 항목 | 처리 |
|---|---|---|
| spec-9 §7.1 | RiskSummary.lawyer_cta 생성 룰 | 룰 폐기, 필드 제거 |
| spec-10 §7.1 | RiskSummary 스키마 `lawyer_cta: bool` 필드 | 스키마에서 제거 |
| spec-12 / spec-13 | LawyerCTAPanel / LawyerLinkCta 컴포넌트 | 제거 + AdminCTAPanel 신규 |
| spec-13 §15.2 | LawyerCTAPanel risk_summary prop | 폐기, AdminCTAPanel prop 으로 대체 |
| spec-15 | 변호사 송출 정책 절 | 삭제 |
| `frontend/src/features/report/LawyerCTAPanel.tsx` | 컴포넌트 파일 | 제거 (plan 단계) |
| `frontend/src/features/report/LawyerLinkCta.tsx` | 컴포넌트 파일 | 제거 (plan 단계) |
| 기획서 `contract-magnifier-proposal.pdf` | "변호사 무료 송출 수익 모델" | 별도 처리 (proposal 수정은 본 spec 범위 외, 팀 결정 사항) |

실제 코드·스펙 수정은 plan 단계에서 진행. 본 spec 은 결정과 영향 범위만 명시.

---

## §7 법적 라인

### §7.1 적용 법령

| 법령 | 조항 | 본 spec 와의 관계 |
|---|---|---|
| 변호사법 §109 | 무자격 법률 사무 처리 금지 | 챗봇이 *법률 판단·승소 예측* 제공 시 위반 |
| 행정사법 §35 | 행정사 아닌 자의 행정서류 작성 대행 금지 | 진정서 *본문 자동 작성* 시 위반 |
| 공인노무사법 §27 | 노무사 아닌 자의 노동 행정서류 작성 금지 | 진정서 *본문 자동 작성* 시 위반 |
| 변호사법 §34 | 알선·소개 수수료 금지 | (해당 없음 — 변호사 추천 UI 폐기됨) |

### §7.2 회피 전략

- **양식·절차 안내 only** — 정형 콘텐츠 제공 (행정서류 자체는 행정사법 §35 무관). 본문 작성은 사용자 본인
- **챗봇은 일반 지식 전달 only** — 가드레일 8 룰 + 시스템 프롬프트로 강제. 사안 적용·평가·예측 거절
- **출처 always 표시** — 챗봇 응답이 법률 자문이 아닌 *정보 제공* 임을 응답마다 footer 한 줄로 명시
- **사용자 본인 책임** — 양식 다운로드 / 작성 / 발송 / 진정 접수 = 모두 사용자 본인 행위. 우리는 *도구 제공자*

### §7.3 회피 안전성 등급

| 항목 | 등급 | 근거 |
|---|---|---|
| 양식·체크리스트 제공 | 안전 | 정형 콘텐츠, §35 무관 |
| 일반 법률 지식 챗봇 | 안전 | 일반 정보 제공 (책·강의·위키와 동일 위치) |
| 능동 권유 + 일반화 표현 | 안전 | 룰 7+8 강제로 사안 적용 분리 |
| 사례 RAG (향후 확장 E) | 회색 | "유사 사례 정보 제공" 으로 한정 시 안전. plan 단계에서 가드레일 강화 필요 |
| 진정서 자동 작성 (미채택) | 위반 위험 | §35 / §27 라인 직격 |

---

## §8 데이터 흐름 / 관찰

### §8.1 챗봇 입력 PII 처리

- 클라이언트 측 송신 직전에 spec-5 의 pre-mask 룰 적용 (주민번호·계좌·전화·주소·이름 placeholder 치환)
- SOLAR 호출은 마스킹된 텍스트로
- 응답 본문도 spec-5 §5.4 의 H-1~H-4 환각 PII 방어 룰 적용

### §8.2 챗봇 응답 저장

- 클라이언트 화면만. 서버 저장 X
- localStorage 에 채팅 history 저장 (사용자 재진입 시 복원). PII 가 입력에 포함됐다면 마스킹된 형태로만 저장
- 패키지 만료 (50 메시지 도달 또는 패키지 expire) 시 localStorage 자동 정리

### §8.3 비용 관찰

- spec-14 의 `cost_events` 테이블에 `stage='chatbot'` 신규 추가
- 1 메시지 = 1 row (input_tokens / output_tokens / model='solar-pro-3' / cost_krw)
- 패키지 1건당 평균 N토큰 추정 (plan 단계에서 실측)

### §8.4 한도 검증

- 클라이언트 카운터 (localStorage) + 서버 검증 (cost_events 합계 vs 패키지 한도)
- 신뢰 경계: 서버가 source-of-truth. 클라이언트 카운터 조작 시 서버에서 차단
- anon 모델에서 패키지 id 매핑: 결제 시 발급된 단기 token (24h 만료) 으로 검증

---

## §9 mock 참조

본 spec 의 결정을 시각으로 비교한 mock HTML:

| 파일 | 목적 |
|---|---|
| `_mockup-spec-17-admin-cta.html` | 진입점 B (AdminCTAPanel 별도) vs C (통합 2 버튼) 비교 — B 채택 |
| `_mockup-spec-17-package-page.html` | 결제 후 페이지 표현 α / β / γ 초기 비교 |
| `_mockup-spec-17-chatbot-exposure.html` | 챗봇 노출 ι / κ / λ / μ 비교 — κ 채택 |
| `_mockup-spec-17-package-page-with-chatbot.html` | α / β / γ + 챗봇 sticky 결합 비교 |
| `_mockup-spec-17-active-chatbot.html` | 능동 발화 (A+B) + α 단일 페이지 최종 — α 채택 |
| `_mockup-spec-17-redesign-entry.html` | 진입 구조 옵션 1/2/3 비교 — 옵션 1 채택 |
| `_mockup-spec-17-card-final.html` | AdminCTAPanel 옵션 1 최종 카드 (전/후 토글 + browse + 준비 중) |

---

## §10 향후 확장 (D-12, MVP 외)

| ID | 항목 | Upstage 활용 | 우선순위 |
|---|---|---|---|
| B | 진정서 헤더 자동 채움 (분석 IE 결과 재활용, 추가 호출 0) | IE (기존 재활용) | 1 (가장 cheap, 큰 가치) |
| D | 증빙 자료 (급여명세·통장사본·근로계약서) 업로드 → 자동 인덱싱 PDF 패키지 | Document Parse 추가 호출 | 2 (실용 가치 강) |
| E | 노동위·고용부 사례 RAG | Solar Embed | 3 (챗봇 깊이 ↑, 가드레일 강화 필요) |
| Case+ | Top 1 → Top 3 (부당해고·근로조건 위반) 케이스 확장 | (기존) | 4 (콘텐츠 제작 비용) |
| A | 사용자 작성 진정서 검토 | Parse + IE + Solar | 5 (B 와 일부 중복) |

본 spec 의 모든 결정은 위 확장 추가 시에도 호환되도록 설계 (가드레일 / 노출 룰 / 비용 관찰 구조).

---

## §11 기존 분석 페이지 호환성 매핑 (plan 단계 React 변환 가이드)

폴리싱 mock (`_mockup-spec-17-polished.html`) 의 시각 결정을 기존 코드 토큰에 그대로 매핑할 수 있도록 정리. mock 의 자체 토큰 (brand-700 / warn-400 등) 은 *시각 검증용 alias* 이며, plan 단계 React 컴포넌트 작성 시 아래 표의 *기존 토큰* 으로 1:1 치환한다.

### §11.1 폰트

| 용도 | 기존 코드 | mock 표기 | plan 단계 |
|---|---|---|---|
| 본문 / 헤딩 | `font-sans` = Pretendard (`/public/fonts/Pretendard-400~800.woff2`) + Noto Sans KR fallback | Noto Sans KR | Pretendard 적용 (CDN 또는 self-host 그대로) |
| eyebrow 라벨 / 통계 / 날짜 | `font-mono` = IBM Plex Mono | sans 의 `num` | `font-mono text-[10-11px] uppercase tracking-[0.18-0.24em]` 그대로 |
| 본문 weight | 400 / 500 / 600 / 700 / 800 | 동일 | 동일 |

### §11.2 색 토큰

| mock 토큰 | 기존 Tailwind 토큰 (`frontend/tailwind.config.ts`) | HSL / hex |
|---|---|---|
| `ink-950` | `text-ink-900` | hsl(222 47% 11%) ≈ #0F172A |
| `ink-700` | `text-ink-700` | hsl(215 25% 27%) |
| `ink-500` | `text-ink-500` | hsl(222 47% 31%) |
| `ink-200` (border) | `border-slate-200` 또는 `border-ink-200` | hsl(213 27% 84%) |
| `ink-50` (배경) | `bg-paper` | hsl(210 40% 98%) ≈ #f8fafc |
| `brand-700` (CTA) | `bg-cta-500` (primary CTA) / `bg-cta-600` (hover) | hsl(201 96% 32%) ≈ #0369A1 |
| `brand-50` (chat 배경) | `bg-cta-300/10` 또는 신규 `--chat-bg` 토큰 정의 | 약 cta-300 의 10% |
| `warn-400` (ctx-label) | `bg-risk-amber` / `text-risk-amber` (필요 시 alpha) | hsl(32 95% 44%) |
| `danger-700` (위험 수) | `text-risk-red` | hsl(0 72% 51%) |
| 위험 카드 배경 | `bg-riskBg-red` / `bg-riskBg-amber` | 기존 토큰 |

**핵심**: mock 의 `brand-700` 은 *시각 placeholder* — 실제는 spec-11 의 Trust & Authority 톤인 `cta-500` (#0369A1) 으로 매핑. plan 단계에서 `brand-*` 토큰을 새로 만들지 않고 기존 `cta-*` 그대로 사용.

### §11.3 eyebrow / 라벨 / 통계 패턴

기존 `ReportHeader` / `RiskSummaryLine` / `SectionLabel` 의 패턴을 그대로 따른다:

```tsx
<span className="font-mono text-[10px] uppercase tracking-[0.24em] text-ink-300">§02</span>
<span className="font-mono text-[10px] uppercase tracking-[0.18em] text-risk-red">위반</span>
<span className="text-[28px] leading-none font-extrabold tabular-nums tracking-[-0.03em] text-risk-red">3</span>
```

본 spec 의 AdminCTAPanel / ChatbotPanel 도 동일 패턴 적용:
- "1회 결제", "메시지 47 / 50", "진행률 25%" 등 = `font-mono text-[10-11px] uppercase tracking-[0.18em]`
- 가격 "9,900" / 카운터 num = `tabular-nums tracking-[-0.03em]`
- "Step 1 컨텍스트" pill 의 라벨 텍스트 = `font-mono uppercase tracking-[0.16em]`

### §11.4 카드 / shadow / radius

기존 `RiskCard` 의 패턴 그대로:
- container: `bg-white border border-slate-200 rounded-lg shadow-card hover:shadow-cardHover transition-shadow`
- AdminCTAPanel: ink-800 hero + amber accent (§3.5). RiskCard 의 border-2 accent variant 미적용
- radius: 기본 `rounded-lg` (= `--radius`). mock 의 `rounded-2xl` 는 `rounded-lg` 로

### §11.5 ReportLayout grid 안 위치

기존:
```tsx
<section className="grid grid-cols-1 lg:grid-cols-12 gap-x-8 gap-y-8">
  <aside className="lg:col-span-5">{/* sticky ClauseViewer */}</aside>
  <article className="lg:col-span-7 space-y-8">
    <div>{/* RiskList */}</div>
    <LawyerCTAPanel ... />   {/* 폐기 */}
  </article>
</section>
```

본 spec 적용 후:
```tsx
<article className="lg:col-span-7 space-y-8">
  <div>{/* RiskList */}</div>
  <AdminCTAPanel report={report} />   {/* 신규, LawyerCTAPanel 자리 그대로 */}
</article>
```

AdminCTAPanel 노출 룰 (non-green 조항 ≥1, §3.2) 미충족 시 `return null` — RiskList 직후 패널 자체가 사라짐.

### §11.6 ChatbotPanel sticky 위치

기존 ReportLayout 은 `data-testid="report-layout"` 아래 단일 컨테이너. ChatbotPanel 은 *AppShell 레벨* (ReportLayout 외부) 에 portal/fixed 로 두는 게 자연:

- **분석 리포트 화면**: 우하단 `position: fixed` 잠긴 bubble + 호기심 풍선 (κ). 클릭 시 결제 모달
- **패키지 페이지 (결제 후)**: 우측 `lg:w-[360px]` sidebar 펼침. 모바일은 우하단 bubble → tap 시 bottom sheet (plan 단계 확정)
- z-index: spec-12 의 z-index scale 따름 (modal-overlay 보다 낮음)

### §11.7 모션 토큰

기존 `tailwindcss-animate` 플러그인 + accordion 0.2s ease-out. 본 spec 추가:

| 신규 패턴 | 토큰화 안 |
|---|---|
| `duration-200 ease-out-soft` (cubic-bezier(.22,1,.36,1)) | `tailwind.config.ts` 의 `transitionTimingFunction.out-soft` 신규 추가 |
| 챗봇 메시지 entrance stagger (80/220/380ms) | `@keyframes msg-in` + `animation-delay` |
| float (잠긴 bubble 풍선) | `@keyframes floaty` 3.2s infinite |
| progress fill (체크리스트) | `transition: width 600ms ease-out-soft` |

모두 `prefers-reduced-motion: reduce` 매체쿼리에서 비활성.

### §11.8 신규 파일 / 폴더 (plan 단계 생성)

```
frontend/src/features/admin-actions/
  AdminCTAPanel.tsx              # ReportLayout 안에서 LawyerCTAPanel 자리 대체 (옵션 1 카드)
  scenarios.ts                   # 5 시나리오 메타 상수 — AdminCTAPanel + 세부 페이지 재설계 공용
  dimensions.ts                  # AdminCTAPanel 노출·카운트 룰 (non-green 조항 전체)
  PackagePage.tsx                # 결제 후 라우트
  PackageSteps.tsx               # 4 단계 카드 + 체크리스트 (localStorage)
  ChatbotPanel.tsx               # 우측 sidebar + 능동 발화
  ChatbotBubble.tsx              # 잠긴 bubble (분석 리포트용)
  PaymentModal.tsx               # 결제 모달 (κ 클릭 시)
  __tests__/
```

기존 `frontend/src/features/report/LawyerCTAPanel.tsx` / `LawyerLinkCta.tsx` 는 제거.

---

## §12 의존·영향 요약

```
spec-17 depends on:
  spec-9 (위험 dimension 매핑 — AdminCTAPanel 노출 룰)
  spec-10 (api-contract — 신규 endpoint 필요 시 plan 단계 확정)
  spec-11 (design-system — 본 spec 의 시각 명세는 기존 토큰 준수)
  spec-12 (frontend-architecture — AdminCTAPanel / Chatbot 컴포넌트 위치)
  spec-13 (ui-interactions — 패널 인터랙션, 챗봇 sticky 동작)
  spec-14 (observability — cost_events stage='chatbot' 추가)
  spec-15 (domain-knowledge — 출처 풀, 4 단계 절차 정확성)
  spec-5 (pii-masking — 챗봇 입력·응답 마스킹)
  spec-7 (upstage-integration — Solar Pro 3 추가 호출 패턴)

spec-17 impacts (sync 필요, plan 단계 처리):
  spec-9 §7.1 lawyer_cta 룰 폐기
  spec-10 §7.1 RiskSummary 스키마 lawyer_cta 필드 제거
  spec-12 LawyerCTAPanel / LawyerLinkCta 컴포넌트 제거 + AdminCTAPanel / ChatbotPanel / PackagePage 신규
  spec-13 §15.2 LawyerCTAPanel prop 폐기 + AdminCTAPanel prop 신설
  spec-14 §5 cost_events stage='chatbot' 추가
  spec-15 변호사 송출 정책 절 삭제
  spec-7 §2.6 cost log stage 표에 'chatbot' 1행 추가
```

---

## §13 미해결 항목 (plan 단계로 위임)

- 세부 페이지 (§4) · 챗봇 (§5) 의 5 시나리오 재설계 — 미정. 현 단일 임금체불 케이스 구조 유지. 카드 (§3) 의 CTA·시나리오 링크가 "준비 중" 인 이유 (D-14)
- 시나리오별 빈칸 입력 스키마 + AI 표준 양식 정리 프롬프트 — 세부 페이지 재설계 시 확정
- 협상 도움·신고·재협상 3 시나리오의 세부 콘텐츠 — 세부 페이지 재설계 phase
- PG 연동 (결제 모달 / dummy 결제 / 토큰 발급) — 세부 페이지 재설계 phase
- 메시지 카운터 서버 검증 구체 알고리즘 — plan 단계
- 출처 마스터 리스트 (조문·정부 사이트 URL 풀) — plan 단계, spec-15 와 정합
- 챗봇 응답 latency / streaming 여부 — plan 단계 (spec-7 의 SOLAR 호출 패턴 따름)
- 패키지 id 발급·만료 token 알고리즘 — 세부 페이지 재설계 phase
