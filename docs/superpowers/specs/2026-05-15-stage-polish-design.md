# 분석 단계 폴리쉬 설계 — 에이전트 라벨 + Document/Extraction 모션

분석 페이지 리디자인 후속 폴리쉬. 두 갈래.

## 1. 에이전트 라벨 이름 변경

`frontend/src/i18n/agent-labels.ts` 의 `AGENT_LABEL.name` 4개를 다음 매핑으로 변경. `role` 필드는 유지.

| agent | 이전 | 변경 |
|---|---|---|
| `a` | 기준 검토 | 기준 검토 에이전트 |
| `b` | 사례 검토 | 사례 검토 에이전트 |
| `judge` | 종합 검토 | 종합 검토 에이전트 |
| `verifier` | 표현 점검 | 분석 내용 검증 에이전트 |

a/b/judge 는 ` 에이전트` 접미사. verifier 는 기존 "표현 점검" 이 verifier 의 실제 책임(인용 출처·표준 매칭 검증)을 정확히 가리키지 않아 "분석 내용 검증" 으로 의미 변경 + 접미사.

영향: 두 테스트 픽스처도 새 이름으로 갱신.
- `frontend/src/i18n/__tests__/labels.test.ts` — `AGENT_LABEL.a.name`, `AGENT_LABEL.judge.name` 단언
- `frontend/src/features/analyze/__tests__/ClauseTrace.test.tsx` — "기준 검토" / "표현 점검" 텍스트 단언

다른 곳에서 라벨 문자열 하드코딩이 없는지 한 번 확인하고 발견되면 함께 갱신.

## 2. Document Reading / Extraction 단계 motion 추가

두 디테일 패널에 motion 을 추가해 OCR 인식 / 개인정보 마스킹의 가시성을 높인다. 새 의존성 0 — `frontend/src/globals.css` 에 추가 keyframe 만 등록하고 같은 패턴(`al-*`)으로 노출.

### 2.1 신규 keyframe + 클래스 (globals.css)

기존 `al-pulse`, `al-breathe`, `al-sheen`, `al-rise`, `al-shim`, `al-checkpop`, `al-badgepop`, `al-checkdraw` 옆에 5개 추가.

| 클래스 | keyframe 본문 | 용도 |
|---|---|---|
| `.al-line-draw` | `0% → transform: scaleX(0) opacity: .25` / `100% → transform: scaleX(1) opacity: 1`. duration `1.4s`, ease-out, backwards | done 페이지의 텍스트 라인이 좌→우로 그려진 듯 |
| `.al-table-pulse` | `0%, 60%, 100% → bg cta-700/0.20` / `72% → bg cta-700/0.55`. duration `2.4s`, ease-in-out, infinite | 표 셀 배경이 한 박자 깜박이며 인식되는 느낌 |
| `.al-scan` | `0% → translateY(0) opacity:0` / `8%, 92% → opacity:1` / `100% → translateY(78px) opacity:0`. duration `1.6s`, linear, infinite | running 페이지 위에 OCR 스캐너 라인이 위→아래로 흐름 |
| `.al-typing` | `0% → content:""` / `25% → "."` / `50% → ".."` / `75% → "..."` / `100% → ""`. steps(4), duration `1.4s`, infinite | pending 필드의 "추출 중…" 점 타이핑 |
| `.al-mask-wipe` | 두 자식 레이어 (평문/마스크) 가 4초 루프로 교대. 평문 opacity: `0%,30% → 1` / `40%,90% → 0` / `100% → 1`. 마스크 clip-path: `0%,30% → inset(0 100% 0 0)` / `50%,95% → inset(0 0 0 0)` / `100% → inset(0 100% 0 0)` | 마스킹 값이 평문 → ███ 로 wipe 되는 루프 (개인정보 차단 시각화) |

`prefers-reduced-motion: reduce` 가드를 globals.css 패턴(`@media (prefers-reduced-motion: reduce) { ... }`)에 맞춰 각 신규 클래스에 적용 — `al-scan` / `al-table-pulse` / `al-mask-wipe` 는 정적 종결 상태로 굳히고, `al-typing` 은 끝점 ("...") 으로 고정, `al-line-draw` 는 `transform: none` 으로 즉시 노출.

### 2.2 DocumentReadingDetail.tsx 변경

PAGES 배열 렌더링 그대로. JSX 구조에 다음을 더한다:

- 페이지 컨테이너 `<div className="flex gap-[9px] mb-3">` 의 각 페이지 썸네일에 `al-rise` 클래스 + 인라인 `style={{ animationDelay: `${i * 0.15}s` }}` (sequential reveal)
- 모든 페이지 썸네일의 라인 `<div>` 들에 `al-line-draw` 클래스 + 인라인 `animationDelay`(`${j * 0.15}s`) — line 별 차례로 draw
- `table: true` 인 라인은 추가로 `al-table-pulse` 클래스 (배경 깜박)
- `running: true` 페이지의 자식으로 `<div className="absolute inset-x-0 top-0 h-[2px] al-scan ..." aria-hidden />` 한 줄 추가. 부모 페이지 썸네일은 `relative overflow-hidden` 이어야 함 (현 코드의 `w-[62px] h-20 rounded-[5px] px-1.5 py-[7px] flex flex-col gap-[3.5px] bg-white border` 에 `relative overflow-hidden` 추가)
- 스캐너 라인 자체의 그라데이션 배경은 인라인 `style` 로 (`linear-gradient(180deg, transparent 0%, hsl(var(--cta-700)/0.55) 50%, transparent 100%)`)

### 2.3 ExtractionDetail.tsx 변경

- `FIELDS.map` 의 각 필드 `<div>` 에 `al-rise` + 인라인 `animationDelay`(`${i * 0.08}s`) (sequential)
- `pending: true` 필드 안 "추출 중" 텍스트 뒤에 `<span className="al-typing" />` 추가 (`.al-typing::after` 가 점 사이클을 출력하도록 정의 — 위 keyframe 참조)
- `masked: true` 필드의 표시 영역을 `MaskedValue` 작은 helper 컴포넌트로 추출:
  - props: `{ plain: string; mask: string }`
  - 마크업: `<span className="al-mask-wipe ..." data-plain={plain} data-mask={mask}><span className="plain">{plain}</span></span>` 패턴
  - 픽스처 데이터: `사용자` = `{ plain: "홍길동 대표", mask: "█████" }`, `근로자` = `{ plain: "김민수", mask: "███" }` (현재 `███` 정적 값을 풍부화. mask 의 길이는 plain 의 한글 문자 수와 대략 매칭)
  - 기존 `f.masked` 시그널은 그대로 사용해 분기
- 알림 박스(`bg-amber-50 border ...`) 에 `al-breathe` 클래스 추가 + 박스 안 제목 줄 앞에 `<span className="..." />` shield 링 (`al-pulse` 확장 링 패턴, `riskAmber` 톤) 추가
- PII chips 컨테이너의 각 chip 에 `al-rise` + 인라인 `animationDelay`(`${0.55 + i * 0.2}s`) — 박스 등장 후 순차

### 2.4 모션 디시플린

- 새 motion 은 모두 "한 번만 (sequential reveal) " 또는 "느린 무한 루프" 둘 중 하나. 빠른 무한 루프(시각 피로) 금지
- `al-mask-wipe` 루프 4초는 의도적으로 느림 (한 번 보고 의미 파악 후 자연 잊히도록)
- 모든 motion 은 `prefers-reduced-motion: reduce` 가드 통과

## 3. 영향 없는 부분

- backend: 변경 0
- 분류·검색·comparing·verifier 로직 / SSE 흐름: 변경 0
- 외부 패키지 추가: 0 (Framer Motion 등 도입 없음)
- Tailwind config: 변경 0 (전부 globals.css 안)

## 4. 테스트

### 4.1 라벨 변경 (Track 1)

- `frontend/src/i18n/__tests__/labels.test.ts` — 단언을 새 이름 4개로 갱신 (a, b, judge, verifier 전체)
- `frontend/src/features/analyze/__tests__/ClauseTrace.test.tsx` — "기준 검토" → "기준 검토 에이전트", "표현 점검" → "분석 내용 검증 에이전트" 로 갱신

### 4.2 motion 변경 (Track 2)

- `DocumentReadingDetail` 의 기존 테스트(page-thumb 렌더, running 페이지 식별) 가 그린 유지되는지 확인 (motion 클래스 추가는 기존 단언과 충돌하지 않아야 함). 필요 시 1 케이스 추가 — running 페이지 안에 스캐너 라인 (`.al-scan` 클래스 셀렉터로) 존재 단언
- `ExtractionDetail` — pending 필드 안 `.al-typing` span 존재 단언, masked 필드가 `data-plain`/`data-mask` attribute 를 갖는다는 단언, 알림 박스가 `al-breathe` 클래스를 갖는다는 단언 1 케이스 추가

motion 자체의 시각 동작(시간, 곡선)은 단위테스트 범위 밖. mock HTML 로 시각 확인 + globals.css 의 keyframe 정의 자체로 보증.

## 5. DoD

- `pnpm test` / `pnpm lint` / `pnpm typecheck` 모두 그린
- `git grep "기준 검토\|사례 검토\|종합 검토\|표현 점검"` 결과가 새 이름 4개 + 신규 단언 외엔 없음 (= 잔존 0)
- `globals.css` 신규 keyframe 5개 + `prefers-reduced-motion` 가드 추가됨
- Document/Extraction 두 디테일 패널이 mock HTML 의 motion 셋과 시각적으로 일치
