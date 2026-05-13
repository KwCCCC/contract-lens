/**
 * Backend PII redact 결과 (예: `<NAME_2>`, `<PARTY_15>`, `<PHONE_1>`) 를
 * 사용자 가독성 표현으로 치환한다. 마스킹된 식별자 번호는 유지하여
 * 동일 인물 vs 다른 인물 구분을 보존.
 *
 * 예: "근로자 <NAME_1>은 회사 <PARTY_2>와 계약" → "근로자 [이름1]은 회사 [회사2]와 계약"
 */

const PII_LABEL: Record<string, string> = {
  NAME: "이름",
  PARTY: "회사",
  PHONE: "전화",
  RRN: "주민번호",
  BIZ_NUMBER: "사업자번호",
  EMAIL: "이메일",
  ADDRESS: "주소",
  ROAD_ADDRESS: "주소",
  CARD: "카드",
  ACCOUNT: "계좌",
  PASSPORT: "여권",
};

const PII_PATTERN = /<([A-Z_]+)_(\d+)>/g;

export function formatPii(text: string): string {
  return text.replace(PII_PATTERN, (_, cat: string, n: string) => {
    const label = PII_LABEL[cat] ?? cat.toLowerCase();
    return `[${label}${n}]`;
  });
}
