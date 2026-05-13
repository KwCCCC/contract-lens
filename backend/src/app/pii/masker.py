"""Pre-mask for external Upstage API submissions.

spec-5 §5.3 — 10 PII regex 적용 + (masked_text, mapping) tuple 반환.
spec-9 D-4 — tuple 반환 강제 (단일 string 반환 금지).
"""
from __future__ import annotations

import re
from typing import Final

from app.pii.patterns import (
    ACCOUNT_PATTERN,
    ADDRESS_PATTERN,
    BIZ_NUMBER_PATTERN,
    CARD_PATTERN,
    EMAIL_PATTERN,
    NAME_PATTERN,
    PASSPORT_PATTERN,
    PHONE_PATTERN,
    ROAD_ADDRESS_PATTERN,
    RRN_PATTERN,
)

_KOREAN_SURNAMES: Final[frozenset[str]] = frozenset(
    [
        "김", "이", "박", "최", "정", "강", "조", "윤", "장", "임",
        "한", "오", "서", "신", "권", "황", "안", "송", "류", "전",
        "홍", "고", "문", "양", "손", "배", "백", "허", "유", "남",
        "심", "노", "하", "곽", "성", "차", "주", "우", "구", "민",
        "나", "진", "지", "엄", "채", "원", "천", "방", "공", "현",
        "함", "변", "염", "여", "추", "도", "소", "석", "선", "설",
        "마", "길", "연", "위", "표", "명", "기", "반", "라", "왕",
        "금", "옥", "육", "인", "맹", "제", "모", "탁", "국", "어",
        "은", "편",
    ]
)

_ORDERED: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("ADDRESS", ADDRESS_PATTERN),
    ("ROAD_ADDRESS", ROAD_ADDRESS_PATTERN),
    ("CARD", CARD_PATTERN),
    ("RRN", RRN_PATTERN),
    ("PHONE", PHONE_PATTERN),
    ("BIZ_NUMBER", BIZ_NUMBER_PATTERN),
    ("ACCOUNT", ACCOUNT_PATTERN),
    ("PASSPORT", PASSPORT_PATTERN),
    ("EMAIL", EMAIL_PATTERN),
    ("NAME", NAME_PATTERN),
)


def _is_likely_korean_name(token: str) -> bool:
    return bool(token) and token[0] in _KOREAN_SURNAMES


def _mask_one(
    text: str,
    mapping: dict[str, str],
    inverse: dict[tuple[str, str], str],
    counters: dict[str, int],
) -> str:
    masked = text
    for category, pattern in _ORDERED:
        def _replace(match: re.Match[str], _cat: str = category) -> str:
            raw = match.group(0)
            if _cat == "NAME" and not _is_likely_korean_name(raw):
                return raw
            key = (_cat, raw)
            if key in inverse:
                return inverse[key]
            counters[_cat] = counters.get(_cat, 0) + 1
            placeholder = f"<{_cat}_{counters[_cat]}>"
            mapping[placeholder] = raw
            inverse[key] = placeholder
            return placeholder

        masked = pattern.sub(_replace, masked)
    return masked


def pre_mask_for_external(text: str) -> tuple[str, dict[str, str]]:
    """10 PII regex 를 length-DESC / specific-first 순서로 적용.

    placeholder = `<{CATEGORY}_{n}>` (n = 카테고리별 1-based 일련번호).
    동일 원본 값은 동일 placeholder 재사용 (inverse lookup dedup).
    NAME 은 한국 흔한 성씨 화이트리스트로 false positive (`계약`/`입니다` 등) 차단.

    반환:
        (masked_text, {placeholder: 원본값}) — mapping 으로 복원 시 원본 동일.
    """
    mapping: dict[str, str] = {}
    inverse: dict[tuple[str, str], str] = {}
    counters: dict[str, int] = {}
    masked = _mask_one(text, mapping, inverse, counters)
    return masked, mapping


def pre_mask_for_external_many(
    texts: list[str],
) -> tuple[list[str], dict[str, str]]:
    """list 입력 overload — counter/inverse 누적 공유.

    placeholder index 는 입력 list 전체에 걸쳐 연속. 동일 원본 값 (다른 text 에 등장해도)
    동일 placeholder 재사용. caller 가 list 별 mapping 합치는 책임 회피.

    반환:
        (masked_texts, {placeholder: 원본값}) — mapping 1개로 전체 복원 가능.
    """
    mapping: dict[str, str] = {}
    inverse: dict[tuple[str, str], str] = {}
    counters: dict[str, int] = {}
    masked_list = [_mask_one(t, mapping, inverse, counters) for t in texts]
    return masked_list, mapping
