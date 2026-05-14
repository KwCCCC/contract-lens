"""Pre-mask for external Upstage API submissions.

spec-5 §5.3 — 9 PII regex 적용 + (masked_text, mapping) tuple 반환.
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
    PASSPORT_PATTERN,
    PHONE_PATTERN,
    ROAD_ADDRESS_PATTERN,
    RRN_PATTERN,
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
)


def _intern_name(
    raw: str,
    mapping: dict[str, str],
    inverse: dict[tuple[str, str], str],
    counters: dict[str, int],
) -> str:
    key = ("NAME", raw)
    if key in inverse:
        return inverse[key]
    counters["NAME"] = counters.get("NAME", 0) + 1
    placeholder = f"<NAME_{counters['NAME']}>"
    mapping[placeholder] = raw
    inverse[key] = placeholder
    return placeholder


def _mask_one(
    text: str,
    mapping: dict[str, str],
    inverse: dict[tuple[str, str], str],
    counters: dict[str, int],
    name_whitelist: tuple[str, ...] = (),
) -> str:
    masked = text
    # 화이트리스트 이름은 regex 패스보다 먼저 강제 치환.
    # 긴 이름부터 적용해 짧은 이름이 부분 매치로 먼저 먹는 것을 방지.
    for name in sorted(name_whitelist, key=len, reverse=True):
        if name and name in masked:
            masked = masked.replace(name, _intern_name(name, mapping, inverse, counters))
    for category, pattern in _ORDERED:
        def _replace(match: re.Match[str], _cat: str = category) -> str:
            raw = match.group(0)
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


def _normalize_whitelist(name_whitelist: list[str] | None) -> tuple[str, ...]:
    if not name_whitelist:
        return ()
    seen: dict[str, None] = {}
    for name in name_whitelist:
        cleaned = name.strip()
        if cleaned:
            seen.setdefault(cleaned, None)
    return tuple(seen)


def pre_mask_for_external(
    text: str,
    name_whitelist: list[str] | None = None,
) -> tuple[str, dict[str, str]]:
    """9 PII regex 를 length-DESC / specific-first 순서로 적용.

    placeholder = `<{CATEGORY}_{n}>` (n = 카테고리별 1-based 일련번호).
    동일 원본 값은 동일 placeholder 재사용 (inverse lookup dedup).
    이름은 정규식으로 추정하지 않는다. `name_whitelist` (Information Extract 가
    추출한 당사자명) 의 값만 NAME 으로 강제 치환한다.

    반환:
        (masked_text, {placeholder: 원본값}) — mapping 으로 복원 시 원본 동일.
    """
    mapping: dict[str, str] = {}
    inverse: dict[tuple[str, str], str] = {}
    counters: dict[str, int] = {}
    masked = _mask_one(
        text, mapping, inverse, counters, _normalize_whitelist(name_whitelist)
    )
    return masked, mapping


def pre_mask_for_external_many(
    texts: list[str],
    name_whitelist: list[str] | None = None,
) -> tuple[list[str], dict[str, str]]:
    """list 입력 overload — counter/inverse 누적 공유.

    placeholder index 는 입력 list 전체에 걸쳐 연속. 동일 원본 값 (다른 text 에 등장해도)
    동일 placeholder 재사용. caller 가 list 별 mapping 합치는 책임 회피.
    `name_whitelist` 의 이름값을 NAME 으로 강제 치환한다.

    반환:
        (masked_texts, {placeholder: 원본값}) — mapping 1개로 전체 복원 가능.
    """
    mapping: dict[str, str] = {}
    inverse: dict[tuple[str, str], str] = {}
    counters: dict[str, int] = {}
    whitelist = _normalize_whitelist(name_whitelist)
    masked_list = [_mask_one(t, mapping, inverse, counters, whitelist) for t in texts]
    return masked_list, mapping
