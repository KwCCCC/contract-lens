"""Sample report PII redaction (spec-5 P-1~P-5, spec-15 §10.5.1).

P-1 이름 / P-2 전화 / P-3 주민·사업자번호 / P-4 카드 / P-5 계좌.
parties (sample yaml 의 회사명+근로자명) 도 명시적으로 placeholder 치환.
"""
from __future__ import annotations

from app.pii.masker import pre_mask_for_external


def redact_report(raw_json: str, parties: list[str]) -> str:
    """sample report JSON string 에 PII masking 적용.

    1) parties (회사명·근로자명 등 명시 식별자) → <PARTY_n> placeholder 치환
    2) pre_mask_for_external (9 regex: 전화·주민·카드·계좌·사업자번호·여권·이메일·주소) 적용
    """
    redacted = raw_json
    for idx, party in enumerate(parties, start=1):
        if party:
            redacted = redacted.replace(party, f"<PARTY_{idx}>")
    masked, _mapping = pre_mask_for_external(redacted)
    return masked
