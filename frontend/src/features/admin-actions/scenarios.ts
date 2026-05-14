export type Branch = "pre" | "post";

export type ScenarioMeta = {
  id: string;
  branch: Branch;
  name: string;
  docName: string;
  price: number | null;
  recommended: boolean;
  browseLabel: string;
};

export const SCENARIOS: ScenarioMeta[] = [
  {
    id: "pre-amend",
    branch: "pre",
    name: "수정 요구",
    docName: "조항 수정 요청서",
    price: 5000,
    recommended: true,
    browseLabel: "조항 수정 요청서 (5,000원)",
  },
  {
    id: "pre-negotiate",
    branch: "pre",
    name: "협상 도움",
    docName: "표준 조항 제안 가이드",
    price: null,
    recommended: false,
    browseLabel: "협상 포인트만 보기 (무료)",
  },
  {
    id: "pre-report",
    branch: "pre",
    name: "신고",
    docName: "계약서 미교부·표준 미준수 신고서",
    price: null,
    recommended: false,
    browseLabel: "계약서 미교부 신고 (무료)",
  },
  {
    id: "post-void",
    branch: "post",
    name: "조항 무효 주장",
    docName: "시정 요구 내용증명",
    price: 9900,
    recommended: true,
    browseLabel: "시정 요구 내용증명 (9,900원)",
  },
  {
    id: "post-renegotiate",
    branch: "post",
    name: "재협상",
    docName: "변경 합의서 / 부속합의서",
    price: 9900,
    recommended: false,
    browseLabel: "변경 합의서 · 부속합의서 (9,900원)",
  },
];

export function recommendedScenario(branch: Branch): ScenarioMeta {
  const found = SCENARIOS.find((s) => s.branch === branch && s.recommended);
  if (!found) {
    throw new Error(`no recommended scenario for branch: ${branch}`);
  }
  return found;
}

export function browseScenarios(branch: Branch): ScenarioMeta[] {
  return SCENARIOS.filter((s) => s.branch === branch && !s.recommended);
}

export type RecommendedContent = {
  price: number;
  eyebrow: string;
  h3: string;
  intro: string;
  checklist: [string, string, string];
};

export function recommendedContent(
  branch: Branch,
  riskCount: number,
): RecommendedContent {
  const price = recommendedScenario(branch).price ?? 0;
  if (branch === "pre") {
    return {
      price,
      eyebrow: `위험 조항 ${riskCount}건을 회사에 알리고 싶다면`,
      h3: "조항 수정 요청서 만들기",
      intro:
        "위험 조항을 짚어 회사에 정식으로 수정을 요청하는 문서입니다. 직접 쓰지 않아도 됩니다.",
      checklist: [
        `위험 ${riskCount}건이 빈칸에 미리 채워진 요청서 초안`,
        "내가 빈칸을 채우면 표준 양식으로 자동 정리",
        "완성본 .hwp / .pdf 다운로드",
      ],
    };
  }
  return {
    price,
    eyebrow: `위험 조항 ${riskCount}건의 시정을 요구한다면`,
    h3: "시정 요구 내용증명 만들기",
    intro:
      "이미 서명한 계약의 무효 의심 조항에 대해, 회사에 공식적으로 시정을 요구하는 내용증명입니다.",
    checklist: [
      `위험 ${riskCount}건이 빈칸에 미리 채워진 내용증명 초안`,
      "내가 빈칸을 채우면 표준 양식으로 자동 정리",
      "완성본 .hwp / .pdf 다운로드",
    ],
  };
}
