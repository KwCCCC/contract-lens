# sample-4-complex-B 시연용 리포트 페이지 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `/showcase/sample-4-B` 라우트에서 sample-4-complex-B.pdf 분석을 가장한 mock ReportLayout 이 풀 화면으로 떨어지도록 한다.

**Architecture:** 기존 `ReportLayout` 컴포넌트를 그대로 import 해서 정적 mock `ReportResponse` 를 주입한다. 백엔드/useReport/job 큐 의존성 0. 신규 파일 2개 + router 1줄 수정.

**Tech Stack:** React + TypeScript (Vite), react-router-dom v6, 기존 `components["schemas"]["ReportResponse"]` 타입 (openapi-typescript 생성).

**Spec reference:** `docs/superpowers/specs/2026-05-15-sample-4-B-showcase-design.md`

**File map:**
- Create `frontend/src/features/report/showcase/sample4BMock.ts` — `ReportResponse` 타입 mock 상수 1개 (clauses 7개 + risk_summary)
- Create `frontend/src/features/report/showcase/Sample4BShowcasePage.tsx` — ReportLayout wrapper + AppShell 안에서 정상 렌더되도록 section/max-w 마크업
- Modify `frontend/src/router.tsx` — `/showcase/sample-4-B` route 추가

---

## Task 1: Mock ReportResponse 데이터

**Files:**
- Create: `frontend/src/features/report/showcase/sample4BMock.ts`

- [ ] **Step 1: Create directory and write mock file**

Run: `mkdir -p frontend/src/features/report/showcase`

Then create `frontend/src/features/report/showcase/sample4BMock.ts` with:

```typescript
import type { components } from "@/api/openapi";

type ReportResponse = components["schemas"]["ReportResponse"];
type ClauseCard = components["schemas"]["ClauseCard"];

const CLAUSES: ClauseCard[] = [
  {
    id: "c-probation",
    clause_order: 1,
    page: 1,
    severity: "red",
    dimension_keys: ["probation"],
    summary:
      "수습기간을 6개월로 두고 임금의 80%만 지급한다고 적혀 있습니다. 3개월을 넘는 수습은 임금 100% 지급이 일반적입니다.",
    source_text:
      "제3조 (수습기간) ① 수습기간은 입사일로부터 6개월로 한다. 수습기간 중 임금은 본봉의 80%로 지급한다. ② 수습평가 결과에 따라 갑은 본 계약을 해지할 수 있다.",
    commentary_text:
      "수습 6개월·임금 80% 책정은 최저임금법 시행령상 3개월 초과 시 100% 지급 의무와 다릅니다. 동종 직군 평균 수습 기간(약 2-3개월)을 크게 상회합니다.",
    paragraphs: [
      {
        text: "제3조 (수습기간) ① 수습기간은 입사일로부터 6개월로 한다. 수습기간 중 임금은 본봉의 80%로 지급한다.",
        marks: [
          { text_span: "수습기간은 입사일로부터 6개월로 한다", severity: "red", reason: "3개월 초과" },
          { text_span: "본봉의 80%로 지급한다", severity: "red", reason: "100% 의무 위반 소지" },
        ],
      },
      {
        text: "② 수습평가 결과에 따라 갑은 본 계약을 해지할 수 있다.",
        marks: [],
      },
    ],
    metadata: { has_table: false, has_stamp: false, has_handwriting: false },
    comparisons: {
      standard: {
        relevant: true,
        contract_type: "표준근로계약서 (정규직)",
        source_title: "고용노동부 표준근로계약서",
        source_id: "moel-standard-regular",
        source_url: "https://www.moel.go.kr/info/lawinfo/instruction/list.do",
        diff_text:
          "표준은 수습 3개월 한도, 임금 100% 지급(또는 최저임금의 90% 이상)을 권고합니다.",
      },
      precedent: {
        relevant: true,
        court: "서울중앙지방법원",
        case_number: "2019가단5183822",
        decided_at: "2020-06-11",
        source_id: "scourt-2019gadan5183822",
        source_url: "https://glaw.scourt.go.kr/wsjo/panre/sjo100.do",
        diff_text:
          "수습 6개월·임금 80% 약정에 대해 3개월 초과분의 차액을 임금체불로 인정한 사례가 있습니다.",
      },
      stat: {
        relevant: true,
        value_label: "마케팅·콘텐츠 직군 평균 수습 기간",
        year: 2024,
        industry: "마케팅·콘텐츠 직군",
        source_id: "moel-employment-survey-2024",
        source_url: "https://www.moel.go.kr/info/publict/publictDataList.do",
        diff_text:
          "동종 직군 평균 수습 2.4개월, 수습 임금 평균 본봉의 95% — 본 계약은 기간 2.5배, 임금 -15%p 차이.",
      },
    },
  },
  {
    id: "c-overtime",
    clause_order: 2,
    page: 1,
    severity: "red",
    dimension_keys: ["overtime_premium"],
    summary:
      "월 60시간을 넘는 연장근로에 통상시급의 30%만 가산한다고 적혀 있습니다. 근로기준법은 50% 가산을 정합니다.",
    source_text:
      "제5조 (포괄임금) ① 본 계약상 임금은 월 60시간까지의 연장·야간근로 수당을 포함하는 포괄임금으로 한다. ② 60시간 초과 연장근로분은 통상시급의 30%를 가산하여 별도 지급한다.",
    commentary_text:
      "60시간 초과 연장근로 가산율 30% 는 근로기준법 §56 의 50% 가산 의무와 차이가 있습니다. 강행규정 위반 소지가 있습니다.",
    paragraphs: [
      {
        text: "제5조 (포괄임금) ① 본 계약상 임금은 월 60시간까지의 연장·야간근로 수당을 포함하는 포괄임금으로 한다.",
        marks: [],
      },
      {
        text: "② 60시간 초과 연장근로분은 통상시급의 30%를 가산하여 별도 지급한다.",
        marks: [
          { text_span: "30%를 가산하여", severity: "red", reason: "50% 의무 미달" },
        ],
      },
    ],
    metadata: { has_table: false, has_stamp: false, has_handwriting: false },
    comparisons: {
      standard: {
        relevant: true,
        contract_type: "표준근로계약서 (정규직)",
        source_title: "고용노동부 표준근로계약서 — 임금 조항",
        source_id: "moel-standard-wage",
        source_url: "https://www.moel.go.kr/info/lawinfo/instruction/list.do",
        diff_text:
          "표준은 연장 50%, 야간 50%, 휴일 50% 가산을 명시합니다.",
      },
      precedent: {
        relevant: true,
        court: "대법원",
        case_number: "2010다93707",
        decided_at: "2013-12-18",
        source_id: "scourt-2010da93707",
        source_url: "https://glaw.scourt.go.kr/wsjo/panre/sjo100.do",
        diff_text:
          "근로기준법 §56 의 가산율을 미달하는 약정은 강행규정 위반으로 효력 인정 받지 못한 사례가 있습니다.",
      },
      stat: {
        relevant: true,
        value_label: "5인 이상 사업장 가산수당 50% 준수율",
        year: 2024,
        industry: "전 업종 임금근로자",
        source_id: "moel-overtime-2024",
        source_url: "https://www.moel.go.kr/info/publict/publictDataList.do",
        diff_text:
          "5인 이상 사업장 가산수당 50% 명시 비율 92.4% — 30% 명시는 0.7%.",
      },
    },
  },
  {
    id: "c-annual-leave",
    clause_order: 3,
    page: 1,
    severity: "amber",
    dimension_keys: ["annual_leave"],
    summary:
      "연차유급휴가 근거를 '근로기준법 제56조' 로 적고 있습니다. 연차는 §60 에 규정되어 있고, §56 은 가산수당 조항입니다.",
    source_text:
      "제6조 (연차유급휴가) ① 을은 근로기준법 제56조에 따라 1년간 80% 이상 출근한 경우 15일의 유급휴가를 부여받는다.",
    commentary_text:
      "본 조항이 인용한 근로기준법 §56 은 가산수당 조항이며, 연차유급휴가는 §60 에 규정되어 있습니다. 효력 자체에 직접적 영향은 작으나 분쟁 시 해석상 혼란을 낳을 수 있습니다.",
    paragraphs: [
      {
        text: "제6조 (연차유급휴가) ① 을은 근로기준법 제56조에 따라 1년간 80% 이상 출근한 경우 15일의 유급휴가를 부여받는다.",
        marks: [
          { text_span: "근로기준법 제56조에 따라", severity: "amber", reason: "§60 의 오인용" },
        ],
      },
    ],
    metadata: { has_table: false, has_stamp: false, has_handwriting: false },
    comparisons: {
      standard: {
        relevant: true,
        contract_type: "표준근로계약서 (정규직)",
        source_title: "고용노동부 표준근로계약서 — 연차 조항",
        source_id: "moel-standard-annual-leave",
        source_url: "https://www.law.go.kr/법령/근로기준법/제60조",
        diff_text:
          "표준은 '근로기준법 제60조에 따라' 로 명시합니다. §56 은 가산수당 조항입니다.",
      },
      precedent: {
        relevant: false,
        reason:
          "조문 인용 오기 자체로 효력을 부정한 판례는 확인되지 않습니다.",
      },
      stat: {
        relevant: true,
        value_label: "근로계약서 연차 조항 §60 인용율",
        year: 2024,
        industry: "전 업종",
        source_id: "moel-contract-review-2024",
        source_url: "https://www.moel.go.kr/info/publict/publictDataList.do",
        diff_text:
          "정형 근로계약서에서 연차 근거를 §60 으로 인용한 비율은 99.6%, §56 으로 인용한 사례는 0.2% 미만입니다.",
      },
    },
  },
  {
    id: "c-dismissal",
    clause_order: 4,
    page: 1,
    severity: "red",
    dimension_keys: ["dismissal"],
    summary:
      "회사 사정에 따라 즉시 해지가 가능하고 별도의 보상이나 예고가 요구되지 않는다고 적혀 있습니다. 표준은 30일 전 해고예고입니다.",
    source_text:
      "제8조 (계약의 해지) ① 갑은 회사 사정에 따라 본 계약을 즉시 해지할 수 있으며, 이 경우 별도의 보상이나 예고는 요구되지 아니한다. ② 을이 무단결근 3일 이상, 직무 태만, 회사 기밀 누설 등 사유가 있는 때에도 동일하다.",
    commentary_text:
      "회사 사정에 의한 해지 시 예고 절차가 면제된다고 적혀 있습니다. 근로기준법 §26 은 30일 전 해고예고 또는 30일분 통상임금 지급을 정하고 있어 차이가 큽니다.",
    paragraphs: [
      {
        text: "제8조 (계약의 해지) ① 갑은 회사 사정에 따라 본 계약을 즉시 해지할 수 있으며, 이 경우 별도의 보상이나 예고는 요구되지 아니한다.",
        marks: [
          {
            text_span:
              "즉시 해지할 수 있으며, 이 경우 별도의 보상이나 예고는 요구되지 아니한다",
            severity: "red",
            reason: "근기법 §26 위반 소지",
          },
        ],
      },
      {
        text: "② 을이 무단결근 3일 이상, 직무 태만, 회사 기밀 누설 등 사유가 있는 때에도 동일하다.",
        marks: [],
      },
    ],
    metadata: { has_table: false, has_stamp: false, has_handwriting: false },
    comparisons: {
      standard: {
        relevant: true,
        contract_type: "표준근로계약서 (정규직)",
        source_title: "고용노동부 표준근로계약서 — 해지·해고 조항",
        source_id: "moel-standard-dismissal",
        source_url: "https://www.moel.go.kr/info/lawinfo/instruction/list.do",
        diff_text:
          "표준은 '사용자는 정당한 이유 없이 해고할 수 없으며, 해고 시 30일 전 예고 또는 30일분 통상임금 지급' 으로 정합니다.",
      },
      precedent: {
        relevant: true,
        court: "대법원",
        case_number: "2017다270961",
        decided_at: "2018-09-13",
        source_id: "scourt-2017da270961",
        source_url: "https://glaw.scourt.go.kr/wsjo/panre/sjo100.do",
        diff_text:
          "경영상 필요라도 해고예고 절차를 면제한다는 약정은 강행규정 위반으로 효력 인정 받지 못한 사례가 있습니다.",
      },
      stat: {
        relevant: true,
        value_label: "근로계약서 해고예고 30일 명시 비율",
        year: 2024,
        industry: "전 업종 임금근로자",
        source_id: "moel-dismissal-survey-2024",
        source_url: "https://www.moel.go.kr/info/publict/publictDataList.do",
        diff_text:
          "30일 해고예고 명시 87.0%, '즉시 해지' 명시 1.2% — 본 계약은 하위 1.2% 군에 속합니다.",
      },
    },
  },
  {
    id: "c-non-compete",
    clause_order: 5,
    page: 2,
    severity: "amber",
    dimension_keys: ["non_compete"],
    summary:
      "퇴사 후 동종 업종 5년 종사 금지와 위반 시 1억원 손해배상이 적혀 있습니다. 판례상 1년 초과·보상 없는 경업금지는 효력이 제한될 수 있습니다.",
    source_text:
      "제9조 (비밀유지 및 경업금지) ① 을은 퇴사 후 5년간 동종 업종에 종사하지 아니한다. ② 위반 시 을은 갑에게 1억원을 손해배상금으로 지급한다.",
    commentary_text:
      "영업비밀보호 및 경업금지 약정은 기간·지역·대상·보상의 합리성에 따라 효력이 판단됩니다. 보상 없는 5년 광범위 약정은 효력 인정 받지 못한 사례가 있습니다.",
    paragraphs: [
      {
        text: "제9조 (비밀유지 및 경업금지) ① 을은 퇴사 후 5년간 동종 업종에 종사하지 아니한다.",
        marks: [
          { text_span: "5년간 동종 업종에 종사하지 아니한다", severity: "amber", reason: "기간 과도" },
        ],
      },
      {
        text: "② 위반 시 을은 갑에게 1억원을 손해배상금으로 지급한다.",
        marks: [
          { text_span: "1억원을 손해배상금으로 지급한다", severity: "amber", reason: "손해배상 예정 소지" },
        ],
      },
    ],
    metadata: { has_table: false, has_stamp: false, has_handwriting: false },
    comparisons: {
      standard: {
        relevant: true,
        contract_type: "표준근로계약서 (정규직)",
        source_title: "고용노동부 표준근로계약서",
        source_id: "moel-standard-regular",
        source_url: "https://www.moel.go.kr/info/lawinfo/instruction/list.do",
        diff_text:
          "표준근로계약서에는 경업금지 조항이 포함되어 있지 않으며, 별도 합의 시에도 합리적 기간·보상 명시를 권고합니다.",
      },
      precedent: {
        relevant: true,
        court: "대법원",
        case_number: "2009다82244",
        decided_at: "2010-03-11",
        source_id: "scourt-2009da82244",
        source_url: "https://glaw.scourt.go.kr/wsjo/panre/sjo100.do",
        diff_text:
          "보상 없이 2년을 초과하는 광범위 경업금지 약정은 효력 인정 받지 못한 사례가 있습니다.",
      },
      stat: {
        relevant: true,
        value_label: "마케팅·콘텐츠 직군 경업금지 약정 평균 기간",
        year: 2023,
        industry: "마케팅·콘텐츠 직군",
        source_id: "kli-non-compete-2023",
        source_url: "https://www.moel.go.kr/info/publict/publictDataList.do",
        diff_text:
          "동종 직군 평균 경업금지 기간 0.8년, 손해배상 명시 비율 11% — 본 계약은 기간 6.25배.",
      },
    },
  },
  {
    id: "c-severance",
    clause_order: 6,
    page: 2,
    severity: "red",
    dimension_keys: ["severance_pay"],
    summary:
      "퇴직금을 '통상임금 30일분' 기준으로 산정한다고 적혀 있습니다. 표준과 법령은 평균임금 30일분을 기준으로 합니다.",
    source_text:
      "제10조 (퇴직금) ① 갑은 을이 1년 이상 계속 근로 후 퇴직하는 경우 통상임금의 30일분에 근속년수를 곱한 금액을 퇴직금으로 지급한다.",
    commentary_text:
      "근로자퇴직급여 보장법 §8 은 평균임금 30일분을 기준으로 정합니다. 통상임금이 평균임금보다 작은 일반적 경우 본 계약은 근로자에게 불리합니다.",
    paragraphs: [
      {
        text: "제10조 (퇴직금) ① 갑은 을이 1년 이상 계속 근로 후 퇴직하는 경우 통상임금의 30일분에 근속년수를 곱한 금액을 퇴직금으로 지급한다.",
        marks: [
          { text_span: "통상임금의 30일분", severity: "red", reason: "근퇴법 §8 평균임금 기준" },
        ],
      },
    ],
    metadata: { has_table: false, has_stamp: false, has_handwriting: false },
    comparisons: {
      standard: {
        relevant: true,
        contract_type: "표준근로계약서 (정규직)",
        source_title: "근로자퇴직급여 보장법 §8",
        source_id: "law-retirement-act-art8",
        source_url: "https://www.law.go.kr/법령/근로자퇴직급여보장법/제8조",
        diff_text:
          "법령상 퇴직금은 계속근로 1년에 대하여 평균임금 30일분 이상으로 정해져 있습니다.",
      },
      precedent: {
        relevant: true,
        court: "대법원",
        case_number: "2016다255422",
        decided_at: "2017-05-31",
        source_id: "scourt-2016da255422",
        source_url: "https://glaw.scourt.go.kr/wsjo/panre/sjo100.do",
        diff_text:
          "통상임금 기준 퇴직금 약정은 근퇴법에 미달하여 효력 인정 받지 못한 사례가 있습니다.",
      },
      stat: {
        relevant: true,
        value_label: "정규직 평균임금 대비 통상임금 비율",
        year: 2023,
        industry: "전 업종 임금근로자",
        source_id: "moel-wage-gap-2023",
        source_url: "https://www.moel.go.kr/info/publict/publictDataList.do",
        diff_text:
          "정규직 평균임금/통상임금 격차 평균 12.7% — 본 계약 적용 시 1년차 퇴직금 약 36만원 손실 추정.",
      },
    },
  },
  {
    id: "c-penalty",
    clause_order: 7,
    page: 2,
    severity: "red",
    dimension_keys: ["penalty_predetermined"],
    summary:
      "퇴사 30일 전 통보를 어기면 통상월급 1개월분을 위약금으로 부담시킵니다. 근로기준법 §20 은 위약금 예정을 금지합니다.",
    source_text:
      "제11조 (퇴사 통보) ① 을이 자진 퇴사 시 30일 전에 서면으로 통보하여야 한다. ② 이를 위반하는 경우 을은 갑에게 통상월급의 1개월분을 위약금으로 지급한다.",
    commentary_text:
      "근로기준법 §20 은 사용자가 근로계약 불이행에 대한 위약금 또는 손해배상액을 예정하는 약정을 체결할 수 없도록 정합니다. 강행규정 위반 소지가 있습니다.",
    paragraphs: [
      {
        text: "제11조 (퇴사 통보) ① 을이 자진 퇴사 시 30일 전에 서면으로 통보하여야 한다.",
        marks: [],
      },
      {
        text: "② 이를 위반하는 경우 을은 갑에게 통상월급의 1개월분을 위약금으로 지급한다.",
        marks: [
          { text_span: "통상월급의 1개월분을 위약금으로 지급한다", severity: "red", reason: "근기법 §20 위반" },
        ],
      },
    ],
    metadata: { has_table: false, has_stamp: true, has_handwriting: false },
    comparisons: {
      standard: {
        relevant: true,
        contract_type: "표준근로계약서 (정규직)",
        source_title: "근로기준법 §20 (위약 예정의 금지)",
        source_id: "law-labor-act-art20",
        source_url: "https://www.law.go.kr/법령/근로기준법/제20조",
        diff_text:
          "표준은 위약금 조항을 두지 않고 '30일 전 통보 권고' 만 명시합니다.",
      },
      precedent: {
        relevant: true,
        court: "대법원",
        case_number: "2008다44368",
        decided_at: "2008-10-23",
        source_id: "scourt-2008da44368",
        source_url: "https://glaw.scourt.go.kr/wsjo/panre/sjo100.do",
        diff_text:
          "퇴사 시 위약금 약정은 §20 위반으로 효력 인정 받지 못한 사례가 있습니다.",
      },
      stat: {
        relevant: true,
        value_label: "근로계약서 퇴사 위약금 조항 포함률",
        year: 2024,
        industry: "전 업종 임금근로자",
        source_id: "moel-penalty-survey-2024",
        source_url: "https://www.moel.go.kr/info/publict/publictDataList.do",
        diff_text:
          "퇴사 위약금 조항 포함률 4.1% — 대부분 강행규정 위반으로 효력이 인정되지 않습니다.",
      },
    },
  },
];

export const SAMPLE_4_B_MOCK: ReportResponse = {
  id: "showcase-sample-4-B",
  original_filename: "sample-4-complex-B.pdf",
  created_at: "2026-05-15T09:30:00Z",
  risk_summary: {
    level: "high",
    red_count: 5,
    amber_count: 2,
    green_count: 4,
    total_clauses: 11,
    score: 38,
  },
  clauses: CLAUSES,
};
```

- [ ] **Step 2: Verify typecheck**

Run: `cd frontend && pnpm typecheck`
Expected: PASS (no errors)

- [ ] **Step 3: Commit**

```bash
git add frontend/src/features/report/showcase/sample4BMock.ts
git commit -m "feat(showcase): sample-4-complex-B mock ReportResponse 데이터"
```

---

## Task 2: Showcase 페이지 컴포넌트

**Files:**
- Create: `frontend/src/features/report/showcase/Sample4BShowcasePage.tsx`

- [ ] **Step 1: Write Sample4BShowcasePage**

Create `frontend/src/features/report/showcase/Sample4BShowcasePage.tsx`:

```typescript
import { ReportLayout } from "@/features/report/ReportLayout";

import { SAMPLE_4_B_MOCK } from "./sample4BMock";

export function Sample4BShowcasePage() {
  return (
    <section data-testid="page-report" data-state="loaded">
      <div className="max-w-5xl mx-auto px-6 py-12 sm:py-16">
        <ReportLayout report={SAMPLE_4_B_MOCK} />
      </div>
    </section>
  );
}
```

- [ ] **Step 2: Verify typecheck**

Run: `cd frontend && pnpm typecheck`
Expected: PASS

- [ ] **Step 3: Commit**

```bash
git add frontend/src/features/report/showcase/Sample4BShowcasePage.tsx
git commit -m "feat(showcase): Sample4BShowcasePage — ReportLayout wrapper"
```

---

## Task 3: 라우트 등록

**Files:**
- Modify: `frontend/src/router.tsx`

- [ ] **Step 1: Add import and route**

Edit `frontend/src/router.tsx`. Add the import (sorted with other feature imports) and the route inside `AppShell` children:

Add import (after `ReportPage` import):

```typescript
import { Sample4BShowcasePage } from "@/features/report/showcase/Sample4BShowcasePage";
```

Add route (after the existing `report/:reportId` route, before `admin`):

```typescript
      { path: "showcase/sample-4-B", element: <Sample4BShowcasePage /> },
```

Final routes block should look like:

```typescript
export const routes: RouteObject[] = [
  {
    path: "/",
    element: <AppShell />,
    children: [
      { index: true, element: <LandingPage /> },
      { path: "product", element: <ProductPage /> },
      { path: "analyze/:jobId", element: <AnalyzePage /> },
      { path: "report/:reportId", element: <ReportPage /> },
      { path: "showcase/sample-4-B", element: <Sample4BShowcasePage /> },
      { path: "admin", element: <AdminPage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];
```

- [ ] **Step 2: Verify typecheck**

Run: `cd frontend && pnpm typecheck`
Expected: PASS

- [ ] **Step 3: Verify lint**

Run: `cd frontend && pnpm lint`
Expected: PASS (no new errors)

- [ ] **Step 4: Commit**

```bash
git add frontend/src/router.tsx
git commit -m "feat(showcase): /showcase/sample-4-B 라우트 등록"
```

---

## Task 4: 수동 시각 검증

**Files:** none (verification only)

- [ ] **Step 1: Run dev server**

Run: `cd frontend && pnpm dev`
Expected: Vite dev server starts on port shown in stdout (e.g. http://localhost:5173)

- [ ] **Step 2: Open /showcase/sample-4-B in browser**

Navigate to `http://localhost:<port>/showcase/sample-4-B`.

Expected:
- ReportLayout renders with 2-column grid (좌: ClauseViewer, 우: RiskList + AdminCTAPanel)
- ReportHeader title = "sample-4-complex-B.pdf"
- 우상단 tier badge = "위법 의심" (red dot)
- RiskSummaryLine: 큰 숫자 "5" + "위반 의심 조항", 오른쪽 mini stat 에 "검토 권장 2", "표준 부합 4", "기타 0"
- RiskList: 7개 카드 노출 (5 red + 2 amber). 기본 severity sort 로 red 5개가 위에, amber 2개가 아래

- [ ] **Step 3: Verify card expansion**

Click each RiskCard. Expected:
- ComparisonGrid 전개
- MyQuoteBlock (내 계약 본문) — source_text 인용
- 표준 대비 (green box) — moel.go.kr 또는 law.go.kr 링크
- 판례 대비 (red box) — 대법원/지방법원 사건번호 표시 + glaw.scourt.go.kr 링크 (단 c-annual-leave 는 `relevant: false` 라 회색 박스 + "조문 인용 오기 자체로 효력을 부정한 판례는 확인되지 않습니다." 노출)
- 시장 통계 대비 (amber box) — value_label + year + diff_text

- [ ] **Step 4: Verify ClauseViewer page navigation**

- 좌측 PageNav 로 페이지 1 → 2 전환
- 페이지 1: c-probation, c-overtime, c-annual-leave, c-dismissal 4개 조항 본문 발췌 노출
- 페이지 2: c-non-compete, c-severance, c-penalty 3개 조항 본문 발췌 노출
- RiskCard hover 시 ClauseViewer 가 해당 조항으로 스크롤 + `.clause-anchor[data-active="true"]` 강조

- [ ] **Step 5: Verify mark highlights**

각 조항 본문 안의 위험 문구가 빨강/노랑 배경으로 강조:
- c-dismissal: "즉시 해지할 수 있으며..." 빨강
- c-probation: "수습기간은 입사일로부터 6개월로 한다", "본봉의 80%로 지급한다" 빨강
- c-annual-leave: "근로기준법 제56조에 따라" 노랑
- etc.

- [ ] **Step 6: Verify AdminCTAPanel**

리포트 하단에 변호사 연결 CTA 패널이 노출됨 (red_count + amber_count = 7 > 0 이므로 `hasContractRisk(report) === true`).

- [ ] **Step 7: 스크린샷 (선택)**

발표용 캡처가 필요하면 1920x1080 viewport 로 전체 페이지 스크롤 캡처. Vite HMR 끄고 production build 로 확인하려면:

Run: `cd frontend && pnpm build && pnpm preview`

- [ ] **Step 8: Final commit (있다면)**

검증 중 발견한 micro fix 가 있으면 추가 커밋. 없으면 skip.
