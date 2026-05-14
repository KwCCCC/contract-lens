export type ScenarioMeta = {
  id: string;
  name: string;
  docName: string;
  price: number | null;
  recommended: boolean;
  browseLabel: string;
};

export const SCENARIOS: ScenarioMeta[] = [
  {
    id: "post-void",
    name: "조항 무효 주장",
    docName: "시정 요구 내용증명",
    price: 9900,
    recommended: true,
    browseLabel: "시정 요구 내용증명 (9,900원)",
  },
  {
    id: "post-renegotiate",
    name: "재협상",
    docName: "변경 합의서 / 부속합의서",
    price: 9900,
    recommended: false,
    browseLabel: "변경 합의서 · 부속합의서 (9,900원)",
  },
];

export function recommendedScenario(): ScenarioMeta {
  const found = SCENARIOS.find((s) => s.recommended);
  if (!found) {
    throw new Error("no recommended scenario");
  }
  return found;
}

export function browseScenarios(): ScenarioMeta[] {
  return SCENARIOS.filter((s) => !s.recommended);
}

export type RecommendedContent = {
  price: number;
  eyebrow: string;
  h3: string;
  intro: string;
  checklist: [string, string, string];
};

export function recommendedContent(riskCount: number): RecommendedContent {
  const price = recommendedScenario().price ?? 0;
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
