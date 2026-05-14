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

# 한국 흔한 성씨로 시작하지만 실제로는 일반 명사인 토큰 (계약/근로 도메인 중심).
# NAME_PATTERN 매치 결과가 이 set 에 들어가면 마스킹하지 않는다.
_COMMON_NOUN_STOPLIST: Final[frozenset[str]] = frozenset(
    [
        "임금", "통상", "근로", "근무", "근속", "위약", "위반", "계약",
        "회사", "최저", "최대", "최고", "정상", "정규", "조건", "조항",
        "강제", "강요", "강행", "노동", "노사", "임시", "임직", "임의",
        "장기", "단기", "전속", "전직", "전보", "한도", "한국", "한정",
        "민법", "민사", "기간", "기준", "기본", "기일", "기재", "방식",
        "방법", "변경", "변동", "도덕", "도급", "지급", "지정", "지원",
        "구성", "구체", "구분", "구속", "은행", "보장", "보상", "보존",
        "보호", "보수", "본인", "본조", "본건", "휴일", "휴가", "휴게",
        "휴직", "휴업", "휴직", "연차", "연장", "연봉", "성과", "성취",
        "권한", "권리", "권고", "선택", "선임", "선출", "선발", "허가",
        "허락", "허용", "유급", "유효", "유지", "유의", "도덕", "공휴",
        "공무", "공제", "사용", "사업", "사망", "사고", "사규", "사항",
        "사유", "사임", "이내", "이상", "이하", "이후", "이전", "이외",
        "신청", "신고", "신규", "신의", "양도", "양수", "고용", "고지",
        "고객", "포괄", "포함", "협의", "협조", "협약", "단체", "단순",
        "단시", "단가", "단일", "단지", "전체", "전반", "전국", "전원",
        "도래", "도과", "마감", "마련", "수당", "수습", "수행", "수령",
        "수당", "수정", "급여", "급식", "장소", "장애", "성희", "해고",
        "해지", "해제", "해약", "해당", "야간", "야근", "야외", "휴식",
        "주휴", "주야", "주말", "주간", "월급", "월보", "월차", "월간",
        "일급", "일시", "일정", "일체", "일자", "갑을", "갑과", "을과",
        "갑은", "을은", "본문", "본조", "본법", "본안", "평가", "평일",
        "평소", "평년", "오전", "오후", "퇴직", "퇴사", "퇴근", "출근",
        "출장", "출퇴", "통지", "통보", "통상", "통신", "발생", "발효",
        "발급", "복리", "복지", "복귀", "복무", "복종", "정직", "정원",
        "정확", "결근", "결과", "결정", "결의", "결재", "관련", "관리",
        "관할", "관계", "지각", "지속", "지위", "지점", "본점", "지사",
        "지부", "지국", "산정", "산재", "산출", "유사", "유연", "유보",
        "안전", "안내", "위촉", "위임", "위탁", "위해", "위치", "최종",
        "성실", "성과", "겸직", "비밀", "비공", "비례", "비위", "특별",
        "위약금", "주식회사", "주식", "주의", "이행", "이의", "조회",
        "조직", "지금", "지난", "지난해", "지난달", "주체", "주관",
        "특정", "특수", "특허", "체결", "체불", "체류", "체크", "초과",
        "초기", "초로", "추가", "추후", "추진", "내용", "내역", "내부",
        "내외", "내년", "내년", "예고", "예외", "예방", "예정", "예약",
        "검토", "검사", "회의", "회사", "회수", "운영", "운임", "원칙",
        "원본", "원직", "원격", "원만", "원만", "직무", "직위", "직원",
        "직책", "직장", "직접", "직급", "직속", "동의", "동일", "동기",
        "동시", "기재", "기숙", "기소", "기일", "기재", "정년", "정상",
        "정직", "정의", "정착", "정책",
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


_PARTICLE_OR_VERBAL_ENDINGS: Final[tuple[str, ...]] = (
    # 조사: 은/는/이/가/을/를/의/에/와/과/도/만/로/요/야 + 두 글자 조사 마저/조차/까지/마다
    "마저", "조차", "까지", "마다", "에서", "에게", "에는", "으로", "이며",
    "은", "는", "이", "가", "을", "를", "의", "에", "와", "과", "도", "만",
    "로", "라", "야",
    # 동사/형용사 어미: 한다/된다/하다/되다/이다 + 한/된/함/됨/임 + 하여/되어/하며
    "한다", "된다", "하다", "되다", "이다", "이며", "하여", "되어", "하며",
    "한", "된", "함", "됨", "임",
)


def _is_likely_korean_name(token: str) -> bool:
    if not token or token[0] not in _KOREAN_SURNAMES:
        return False
    if token in _COMMON_NOUN_STOPLIST:
        return False
    # 명사+조사 또는 동사+어미 결합어 (예: "지급한다", "위약금을", "한다") 차단.
    # 한국 이름의 마지막 음절은 일반적으로 단어 어미가 아니다.
    return all(not token.endswith(ending) for ending in _PARTICLE_OR_VERBAL_ENDINGS)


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
    # 화이트리스트 이름은 휴리스틱 무관하게 regex 패스보다 먼저 강제 치환.
    # 긴 이름부터 적용해 짧은 이름이 부분 매치로 먼저 먹는 것을 방지.
    for name in sorted(name_whitelist, key=len, reverse=True):
        if name and name in masked:
            masked = masked.replace(name, _intern_name(name, mapping, inverse, counters))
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
    """10 PII regex 를 length-DESC / specific-first 순서로 적용.

    placeholder = `<{CATEGORY}_{n}>` (n = 카테고리별 1-based 일련번호).
    동일 원본 값은 동일 placeholder 재사용 (inverse lookup dedup).
    NAME 은 한국 흔한 성씨 화이트리스트로 false positive (`계약`/`입니다` 등) 차단.
    `name_whitelist` 의 이름값은 휴리스틱 무관하게 NAME 으로 강제 치환.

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
    `name_whitelist` 의 이름값은 휴리스틱 무관하게 NAME 으로 강제 치환.

    반환:
        (masked_texts, {placeholder: 원본값}) — mapping 1개로 전체 복원 가능.
    """
    mapping: dict[str, str] = {}
    inverse: dict[tuple[str, str], str] = {}
    counters: dict[str, int] = {}
    whitelist = _normalize_whitelist(name_whitelist)
    masked_list = [_mask_one(t, mapping, inverse, counters, whitelist) for t in texts]
    return masked_list, mapping
