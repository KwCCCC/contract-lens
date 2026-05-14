# PII 이름 마스킹 단순화 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** PII 마스킹의 NAME 정규식 휴리스틱과 하드코딩 이름 리스트 3종을 제거하고, 이름 마스킹을 Information Extract whitelist 단일 경로로 축소한다.

**Architecture:** `masker.py`는 whitelist 강제 치환 + 구조적 패턴 9종(전화·주민·카드·계좌·사업자번호·여권·이메일·주소 2종)만 적용한다. `[가-힣]{2,4}` catch-all NAME 패턴과 그 오탐을 거르려고 둔 `_KOREAN_SURNAMES`/`_COMMON_NOUN_STOPLIST`/`_PARTICLE_OR_VERBAL_ENDINGS`/`_is_likely_korean_name`를 전부 삭제한다. 실 API 검증에서 NAME 정규식 오탐률 약 92%, Information Extract는 4/4 샘플에서 당사자명 100% 추출 확인.

**Tech Stack:** Python 3.12, pytest, ruff, mypy --strict, uv

**Spec:** `docs/superpowers/specs/2026-05-14-pii-name-masking-simplification-design.md`

---

## File Structure

| 파일 | 책임 | 이번 변경 |
|------|------|-----------|
| `backend/src/app/pii/masker.py` | PII 마스킹 핵심 — whitelist 강제 치환 + 구조적 정규식 적용 | 하드코딩 리스트 3종 + `_is_likely_korean_name` + NAME 엔트리 + NAME_PATTERN import + NAME 분기 삭제, docstring 수정 |
| `backend/src/app/pii/patterns.py` | PII 정규식 패턴 정의 | `NAME_PATTERN` 삭제 |
| `backend/src/app/prebake/redact.py` | 샘플 리포트 redaction | docstring 문구만 수정 (로직 불변) |
| `backend/tests/pii/test_masker.py` | masker 단위 테스트 | 오탐 회귀 테스트 추가, whitelist 없는 NAME 단언 테스트 수정 |
| `backend/tests/pii/test_patterns.py` | 패턴 단위 테스트 | 패턴 개수 9로 수정, NAME 패턴 테스트 삭제 |

작업 디렉토리는 `backend/`. 모든 `uv run ...` 명령은 `backend/`에서 실행한다.

---

### Task 1: NAME 정규식 휴리스틱 제거 (masker.py + patterns.py + 의존 테스트)

**Files:**
- Modify: `backend/src/app/pii/masker.py`
- Modify: `backend/src/app/pii/patterns.py`
- Test: `backend/tests/pii/test_masker.py`, `backend/tests/pii/test_patterns.py`

- [ ] **Step 1: 오탐 회귀 테스트 추가**

`backend/tests/pii/test_masker.py` 끝에 다음 테스트 함수를 추가한다.

```python
def test_common_noun_not_masked_without_whitelist() -> None:
    # 이름 정규식 휴리스틱 제거: 계약서 일반 용어는 NAME 으로 마스킹되지 않는다.
    text = "지급일 주휴수당 지급방법"
    masked, mapping = pre_mask_for_external(text)
    assert masked == text
    assert mapping == {}
```

- [ ] **Step 2: 회귀 테스트가 실패하는지 확인**

Run: `uv run pytest tests/pii/test_masker.py::test_common_noun_not_masked_without_whitelist -v`
Expected: FAIL — 현재 NAME 정규식이 "지급일"·"주휴수당"·"지급방법"을 `<NAME_n>`으로 마스킹하므로 `masked == text` 단언이 깨진다.

- [ ] **Step 3: masker.py 전체를 아래 내용으로 교체**

`backend/src/app/pii/masker.py` 전체를 다음으로 덮어쓴다.

```python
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
```

- [ ] **Step 4: patterns.py에서 NAME_PATTERN 삭제**

`backend/src/app/pii/patterns.py`의 다음 블록(파일 상단 `import re` 다음)을 삭제한다.

```python
NAME_PATTERN: re.Pattern[str] = re.compile(
    r"(?<![가-힣])[가-힣]{2,4}(?![가-힣])",
    re.UNICODE,
)

```

삭제 후 파일은 `import re` → 빈 줄 → `PHONE_PATTERN: ...` 으로 이어진다. `import re`는 나머지 패턴이 계속 사용하므로 유지한다.

- [ ] **Step 5: test_patterns.py 수정**

`backend/tests/pii/test_patterns.py`에서 `test_exactly_10_patterns`를 다음으로 교체한다.

```python
def test_exactly_9_patterns() -> None:
    names = [n for n in dir(P) if n.endswith("_PATTERN") and not n.startswith("_")]
    assert len(names) == 9, names
```

그리고 `test_name_pattern_korean` 함수를 통째로 삭제한다.

```python
def test_name_pattern_korean() -> None:
    assert P.NAME_PATTERN.search("홍길동")
```

- [ ] **Step 6: test_masker.py의 의존 테스트 2건 수정**

`backend/tests/pii/test_masker.py`에서 `test_multiple_categories`를 다음으로 교체한다 (whitelist 없이 NAME 마스킹을 단언하던 부분을 whitelist 전달로 수정).

```python
def test_multiple_categories() -> None:
    text = "홍길동 010-1234-5678 hong@example.com 900101-1234567"
    _masked, mapping = pre_mask_for_external(text, name_whitelist=["홍길동"])
    keys = set(mapping.keys())
    assert any("PHONE" in k for k in keys)
    assert any("EMAIL" in k for k in keys)
    assert any("RRN" in k for k in keys)
    assert any("NAME" in k for k in keys)
```

그리고 `test_name_whitelist_dedup_with_regex_name`을 다음으로 교체한다 (regex NAME 패스가 사라졌으므로 명칭·주석을 whitelist 단일 경로 dedup 의미로 정리).

```python
def test_name_whitelist_dedup_same_name_repeated() -> None:
    # 같은 화이트리스트 이름이 한 텍스트에 여러 번 나오면 동일 placeholder 재사용.
    masked, mapping = pre_mask_for_external(
        "김민수 그리고 김민수", name_whitelist=["김민수"]
    )
    assert masked.count("<NAME_1>") == 2
    assert mapping == {"<NAME_1>": "김민수"}
```

- [ ] **Step 7: pii 테스트 전체 통과 확인**

Run: `uv run pytest tests/pii/ -v`
Expected: PASS — `test_common_noun_not_masked_without_whitelist` 포함 전부 통과. NAME_PATTERN 참조가 남아 있으면 `test_patterns.py`에서 `AttributeError`가 나므로 Step 4/5 누락 여부를 확인한다.

- [ ] **Step 8: redact.py 소비 테스트 통과 확인**

masker.py는 `redact.py`·`analyze.py`가 소비하므로 회귀가 없는지 확인한다.

Run: `uv run pytest tests/pii/ tests/prebake/ -v`
Expected: PASS

- [ ] **Step 9: lint + 타입 체크**

Run: `uv run ruff check src/app/pii src/app/prebake tests/pii`
Expected: 통과 (`All checks passed!`). NAME_PATTERN import 잔존 시 unused-import로 잡힌다.

Run: `uv run mypy --strict src/app/pii`
Expected: 통과 (`Success: no issues found`).

- [ ] **Step 10: 커밋**

```bash
git add src/app/pii/masker.py src/app/pii/patterns.py tests/pii/test_masker.py tests/pii/test_patterns.py
git commit -m "refactor(pii): NAME 정규식 휴리스틱 제거 — whitelist 단일 경로로 축소"
```

---

### Task 2: redact.py docstring 정리

**Files:**
- Modify: `backend/src/app/prebake/redact.py`

- [ ] **Step 1: redact_report docstring 수정**

`backend/src/app/prebake/redact.py`의 `redact_report` 함수 docstring 중 다음 줄을

```
    2) pre_mask_for_external (10 regex: 이름·전화·주민·카드·계좌·...) 적용
```

다음으로 교체한다 (이름은 step 1의 `parties` 치환이 담당, `pre_mask_for_external`은 구조적 패턴 9종만 적용).

```
    2) pre_mask_for_external (9 regex: 전화·주민·카드·계좌·사업자번호·여권·이메일·주소) 적용
```

로직은 변경하지 않는다. 모듈 상단 docstring의 "P-1 이름"은 `parties` 치환으로 여전히 충족되므로 그대로 둔다.

- [ ] **Step 2: prebake 테스트 통과 확인**

Run: `uv run pytest tests/prebake/ -v`
Expected: PASS

- [ ] **Step 3: 커밋**

```bash
git add src/app/prebake/redact.py
git commit -m "docs(pii): redact_report docstring을 9 regex 기준으로 정정"
```

---

## 최종 검증

- [ ] **pii + prebake 테스트 그린**

Run: `uv run pytest tests/pii/ tests/prebake/`
Expected: PASS

- [ ] **lint + 타입 체크 그린**

Run: `uv run ruff check src/app/pii src/app/prebake tests/pii`
Run: `uv run mypy --strict src/app/pii`
Expected: 둘 다 통과

- [ ] **삭제 확인**

Run: `grep -rn "_KOREAN_SURNAMES\|_COMMON_NOUN_STOPLIST\|_PARTICLE_OR_VERBAL_ENDINGS\|_is_likely_korean_name\|NAME_PATTERN" src/app`
Expected: 출력 없음 (exit 1) — 하드코딩 리스트 3종, 휴리스틱 함수, NAME_PATTERN 참조가 모두 사라짐
