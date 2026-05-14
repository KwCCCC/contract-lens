const DIMENSION_LABEL: Record<string, string> = {
  wage_weekly_rest: "임금·주휴수당",
  annual_leave: "연차유급휴가",
  probation: "수습기간",
  penalty_predetermined: "위약금·손해배상 예정",
  dismissal: "해고예고·해고사유",
  contract_period: "계약기간·갱신",
  non_compete: "경업금지",
  overtime_premium: "가산수당 (연장/야간/휴일)",
  social_insurance: "4대보험",
  severance_pay: "퇴직금",
};

export function clauseTitle(dimensionKeys: string[]): string {
  return dimensionKeys.map((k) => DIMENSION_LABEL[k] ?? k).join(" · ");
}
