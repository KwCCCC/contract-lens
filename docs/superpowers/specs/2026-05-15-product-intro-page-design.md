# 제품 소개 페이지 — 파이프라인 스토리

## 1. 배경과 동기

랜딩 페이지(`features/landing/`)는 소상공인 사용자에게 가치를 설득하는 진입 화면이고, 분석·리포트 페이지는 실제 작동 화면이다. 그러나 해커톤 심사위원이나 처음 방문한 사람이 "계약돋보기가 내부에서 어떻게 동작하는지"를 한눈에 보는 화면이 없다. 랜딩의 `MissionSection`은 서비스 의의를 짧게 짚을 뿐, 파이프라인 단계나 제품 화면을 보여주지 않는다.

별도 라우트의 제품 소개 페이지를 신설해, 업로드한 계약서가 비교 리포트로 바뀌는 4단계 파이프라인을 단계별 figure와 함께 보여준다. 레퍼런스는 채널톡 "ALF RAG" 소개 페이지지만, 다크 히어로 + 기능 카드 그리드 구조 대신 "파이프라인 스토리" 구조를 택한다 — 이 페이지의 1차 목적이 마케팅 설득이 아니라 작동 원리 전달이기 때문이다.

## 2. 목표와 범위

### 목표

- 심사위원·방문자가 4단계 파이프라인(문서 읽기 → 항목 추출 → 표준·판례 대조 → 리포트 정리)을 스크롤하며 이해하게 한다.
- 각 단계에서 어떤 Upstage API/에이전트가 무슨 일을 하는지 figure로 드러낸다.
- 랜딩과 동일한 디자인 언어를 유지해 같은 제품으로 읽히게 한다.

### 범위에 포함

- 신규 라우트 `/product`와 `features/product/` 디렉토리 전체.
- `router.tsx` 라우트 등록, `Header.tsx` 네비 항목 추가.
- 히어로 + 작동 원리 인트로 + 4단계 스파인 + 간단한 푸터.
- 단계별 figure 컴포넌트 5종 (모두 손으로 짠 정적 HTML/CSS 목업).

### 범위에서 제외

- 랜딩 페이지(`features/landing/`) 변경. 푸터는 공유 컴포넌트로 추출하지 않고 제품 페이지에 따로 작성한다(§5.4).
- 분석 페이지 리디자인(`2026-05-15-analyze-page-redesign-design.md`의 16-task plan). 본 페이지의 분석 figure는 그 리디자인 결과를 손으로 묘사하지만, 실제 분석 페이지 구현과는 분리돼 있다.
- 실제 화면 스크린샷 캡처, 실 컴포넌트(AnalyzePage/ReportPage) 임베드. figure는 전부 정적 목업 컴포넌트다.
- 기능 카드 그리드, 큰 CTA 밴드. 히어로의 버튼 외 별도 전환 유도는 두지 않는다.

## 3. 전체 구조 — 파이프라인 스토리

위에서 아래로 스크롤되는 한 페이지. 라이트 톤(랜딩과 동일한 `paper` 배경)을 끝까지 유지한다.

| 섹션 | 내용 |
|---|---|
| 헤더 | 공용 `AppShell` 헤더. 네비에 "제품 소개" 추가 |
| 히어로 | 한 줄 가치 문구 + 히어로 figure A (스타일라이즈드 분석 화면) |
| 작동 원리 인트로 | "업로드부터 리포트까지, 4단계" 짧은 안내 |
| 4단계 스파인 | 가운데 세로선 + 번호 뱃지, 좌우 교차 배치된 단계 4개 |
| 푸터 | 랜딩과 동일 내용의 간단한 푸터 (브랜드·위탁 고지·변호사법 §109 면책) |

## 4. 섹션별 상세

### 4.1 히어로

라이트 배경에 좌우 2열. 왼쪽은 텍스트, 오른쪽은 히어로 figure A.

- eyebrow: "Upstage AI · 4종 API 파이프라인"
- 제목: "계약서 한 장이 리포트가 되기까지, 4단계." — 핵심 구("리포트가 되기까지")에 랜딩과 같은 cta 색 하이라이트.
- lede: 업로드한 계약서가 어떤 과정을 거쳐 비교 리포트가 되는지 단계별로 보여준다는 한 문단.
- 버튼 2개: "계약서 올려보기"(랜딩 업로드 흐름으로), "샘플 리포트 보기". 이 페이지의 유일한 전환 유도다.
- 히어로 figure A: §5.1.

### 4.2 작동 원리 인트로

가운데 정렬 짧은 블록. tag "작동 원리" + 제목 "업로드부터 리포트까지, 4단계" + 한 줄 부연("각 단계가 화면에 그대로 펼쳐집니다"). 스파인의 도입부 역할만 한다.

### 4.3 4단계 스파인

가운데 세로선을 따라 단계 카드가 좌우로 교차한다. 각 단계는 번호 뱃지(원형, navy 보더) + 텍스트 블록 + figure로 구성된다.

| 단계 | 텍스트 배지 | figure | figure 톤 |
|---|---|---|---|
| 1 문서 읽기 | Upstage Document Parse | 페이지 인식 진행 (썸네일 + subtrail) | 스타일라이즈드 |
| 2 항목 추출 | Upstage Information Extract | 추출 항목 4종 + 개인정보 보호 박스 | 스타일라이즈드 |
| 3 표준·판례 대조 | Solar Pro 3 · RAG | 분석 페이지 (조항 리스트 + loop 대화 피드) | 스크린샷 톤 |
| 4 리포트 정리 | Solar Pro 3 | 비교 리포트 (위험도 요약 + 4단 비교 카드) | 스크린샷 톤 |

교차 순서: 1은 텍스트 왼쪽/figure 오른쪽, 2는 반전, 3은 1과 동일, 4는 반전.

각 단계 텍스트는 무엇을 하는지 2~3문장. 단계 1·2의 figure는 작고 단순(스타일라이즈드), 단계 3·4의 figure는 실제 화면 밀도를 살린 스크린샷 톤이다 — figure 톤 결정(§5)을 따른다.

### 4.4 푸터

랜딩 `LandingPage.tsx`의 `Footnote`와 같은 내용(브랜드 한 줄 / 위탁 고지 / 변호사법 §109 면책 문구)을 제품 페이지 안에 별도 컴포넌트로 작성한다. 면책 문구는 양쪽이 동일해야 하므로 텍스트를 정확히 일치시킨다. 공유 컴포넌트 추출은 하지 않는다 — 랜딩 파일을 건드리지 않기 위한 결정이다(D-01).

## 5. figure 컴포넌트와 슬롯 패턴

### 5.1 figure 종류

`features/product/figures/`에 정적 presentational 컴포넌트 5종. 전부 손으로 짠 HTML/CSS 목업이며 SSE·react-query·router 의존이 없다. 표시 데이터(제4조 위약금, 상가 임대차계약서 등)는 컴포넌트 안에 하드코딩된 시연용 예시다.

- `AnalyzeLoopFigure` — 히어로 figure A. 슬롯 컨베이어 레일 + agentic loop 대화 슬롯. 스타일라이즈드 톤.
- `DocumentParseFigure` — 단계 1. 페이지 썸네일 인식 + subtrail. 스타일라이즈드 톤.
- `ExtractionFigure` — 단계 2. 추출 항목 그리드 + 개인정보 보호 칩 박스. 스타일라이즈드 톤.
- `AnalyzeScreenFigure` — 단계 3. 분석 페이지 (단계 칩 레일 + 조항 리스트 + loop 대화 피드). 스크린샷 톤.
- `ReportScreenFigure` — 단계 4. 비교 리포트 (위험도 요약 3종 + 4단 비교 카드). 스크린샷 톤.

### 5.2 figure 톤

히어로 figure(`AnalyzeLoopFigure`)와 단계 1·2 figure는 단순화·이상화한 스타일라이즈드 톤. 단계 3·4 figure(`AnalyzeScreenFigure`, `ReportScreenFigure`)는 실제 화면의 정보 밀도·비율을 살린 스크린샷 톤. 두 톤 모두 정적 HTML/CSS이며 디자인 토큰(§7)을 공유한다.

### 5.3 슬롯 패턴

`PipelineStep`은 figure를 `figure: ReactNode` prop으로 받는다. 어떤 figure를 어느 단계에 끼울지는 `ProductPage`에서만 배선한다.

```
<PipelineStep n={3} side="left" badge="Solar Pro 3 · RAG"
  title="표준·판례 대조" body="..." figure={<AnalyzeScreenFigure />} />
```

분석 페이지 figure(`AnalyzeLoopFigure`, `AnalyzeScreenFigure`)는 분석 페이지 리디자인 결과를 묘사한다. 리디자인 ship 전까지는 figure가 실제 화면보다 앞서 있지만, figure가 정적 목업이라 실 구현과 분리돼 있다. 교체가 필요해지면 해당 figure 컴포넌트 내용을 고치거나 새 컴포넌트로 교체하고 `ProductPage`의 배선 한 줄만 바꾼다. figure를 데이터로 파라미터화하지는 않는다 — 시연용 정적 목업에는 과한 유연성이다(D-02).

### 5.4 푸터 처리 결정

랜딩 푸터를 `components/layout/`로 추출해 공유하지 않는다. 제품 페이지에 별도 푸터 컴포넌트를 둔다. 근거: 랜딩 페이지 변경을 본 작업 범위에서 제외(§2). 면책 문구 동기화는 텍스트를 정확히 복제하는 것으로 처리한다.

## 6. 라우팅과 진입

- `router.tsx`: `AppShell` children에 `{ path: "product", element: <ProductPage /> }` 추가.
- `Header.tsx`: `NAV_ITEMS`에 `{ to: "/product", label: "제품 소개", isActive: (p) => p.startsWith("/product") }` 추가. 홈 다음에 배치.
- 히어로 버튼 2개는 모두 랜딩(`/`)으로 이동하는 `Link`다. 랜딩이 업로드 흐름(`UploadModal`)과 샘플 리포트(`SamplesSection`)를 모두 가지고 있으므로, 제품 페이지는 업로드 모달이나 config 쿼리를 끌어오지 않고 랜딩으로 넘긴다 — 제품 페이지를 랜딩에 결합시키지 않기 위한 선택이다(D-03). "계약서 올려보기"는 `/`, "샘플 리포트 보기"는 `/`로 이동하되 구현 단계에서 SamplesSection 앵커 연결 여부를 정한다.

## 7. 디자인 토큰·리빌·반응형

- 디자인 토큰: 전부 `globals.css`의 기존 토큰(Pretendard, `ink-*`, `paper`, `cta-*`, `risk-*`)과 Tailwind 클래스. 랜딩과 동일한 시각 언어. 신규 토큰 없음.
- 스크롤 리빌: 랜딩의 `useReveal` 훅을 재사용한다. 히어로 요소와 각 `PipelineStep`이 스크롤 진입 시 페이드업한다. 신규 의존성 없음.
- 반응형: 데스크탑 스파인은 `1fr · 56px · 1fr` 그리드. `sm:` 미만에서는 figure가 텍스트 아래로 쌓이고 가운데 세로선을 숨긴다. 히어로 2열도 모바일에서 1열로. 랜딩의 반응형 패턴을 따른다.

## 8. 컴포넌트 구조

```
features/product/
  ProductPage.tsx        // 섹션 조립: 히어로 → 인트로 → 스파인 → 푸터. figure 배선 위치.
  ProductHero.tsx        // 라이트 히어로 + figure 슬롯
  PipelineSteps.tsx      // 4단계 스파인 컨테이너 (가운데 세로선)
  PipelineStep.tsx       // 단계 1개 (n, side, badge, title, body, figure prop). 4회 재사용.
  ProductFooter.tsx      // 간단한 푸터 (랜딩 Footnote 내용 복제)
  figures/
    AnalyzeLoopFigure.tsx
    DocumentParseFigure.tsx
    ExtractionFigure.tsx
    AnalyzeScreenFigure.tsx
    ReportScreenFigure.tsx
```

각 figure와 `PipelineStep`은 자기 입력만 의존하고 독립적으로 렌더·테스트된다. `ProductPage`가 유일한 조립·배선 지점이다.

## 9. 테스트

- 라우팅: `/product`가 `ProductPage`로 해석된다.
- 헤더: `NAV_ITEMS`에 "제품 소개"가 있고 `/product`에서 active로 표시된다.
- `ProductPage`: 히어로·작동 원리 인트로·4단계 스파인·푸터 4개 섹션이 모두 렌더된다.
- `PipelineStep`: `figure` prop으로 전달한 노드가 렌더되고, `side`에 따라 좌우 배치가 바뀐다.
- figure 5종: 각 컴포넌트가 props 없이 크래시 없이 렌더된다 (순수 정적).
- `ProductFooter`: 변호사법 §109 면책 문구가 포함된다.

## 10. 결정 기록

- **D-01 — 푸터 공유 추출 안 함**: 랜딩 푸터를 공유 컴포넌트로 빼지 않고 제품 페이지에 별도 작성. 근거 = 랜딩 변경을 범위에서 제외. 비용 = 면책 문구 중복.
- **D-02 — figure 슬롯 패턴, 데이터 파라미터화 안 함**: figure는 `PipelineStep`의 `figure` prop으로 주입, 교체는 `ProductPage` 배선 한 줄. figure 내용을 데이터로 파라미터화하지는 않음. 근거 = 시연용 정적 목업에 데이터 파라미터화는 과함.
- **D-03 — 히어로 버튼은 랜딩으로 이동만**: 제품 페이지 히어로 버튼은 `UploadModal`을 직접 열지 않고 랜딩(`/`)으로 이동한다. 근거 = 제품 페이지가 랜딩의 모달·config 쿼리에 결합되지 않게 함.
