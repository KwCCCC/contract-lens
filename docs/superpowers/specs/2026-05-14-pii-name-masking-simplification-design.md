# PII 이름 마스킹 단순화 — 설계

## 배경

`backend/src/app/pii/masker.py`의 이름 마스킹은 두 경로로 동작한다.

1. **whitelist 강제 치환** — Information Extract가 추출한 `employer_name`/`employee_name`을 정확 문자열로 치환.
2. **NAME 정규식 휴리스틱** — `NAME_PATTERN`(`[가-힣]{2,4}`) catch-all로 잡고, 하드코딩된 `_KOREAN_SURNAMES`(77개) + `_COMMON_NOUN_STOPLIST`(200+개) + `_PARTICLE_OR_VERBAL_ENDINGS`로 오탐을 거른다.

2번 휴리스틱의 오탐이 과도하다.

## 실 API 검증

4개 샘플 계약서(`backend/seed/sample_pdfs/`)에 대해 `extract` + `parse` 실 API 호출 후 측정.

| 샘플 | regex NAME 토큰 | 오탐 | 오탐률 |
|------|----------------|------|--------|
| sample-1-normal | 11 | 10 | 91% |
| sample-2-warn | 14 | 13 | 93% |
| sample-3-violation | 11 | 10 | 91% |
| sample-4-live | 17 | 16 | 94% |

발견:

- regex 오탐률 평균 약 92%. stoplist 200개가 있음에도 `지급일`·`주휴수당`·`고용보험`·`최저시급`·`성실히`·`지급방법` 등 계약서 핵심 용어가 `<NAME_n>`으로 잘못 마스킹된다. 마스킹된 텍스트가 그대로 Solar Pro 3로 전달되면 조항 의미가 손상된다.
- Information Extract는 4/4 샘플에서 `employer_name`과 `employee_name`을 정확히 추출했다. 개인명·회사명 커버리지 100%.
- regex는 띄어쓰기가 포함된 회사명("주식회사 테크스타트")을 통째로 잡지 못하고 `모닝브루`·`신촌점`·`한밤별` 같은 조각만 오탐으로 잡는다. 실제 PII는 놓치고 일반명사를 잡는다.

결론: NAME 정규식 휴리스틱을 제거하고 이름 마스킹을 whitelist 단일 경로로 축소한다. 오탐 92% -> 0%, 진짜 당사자명 커버리지는 회사명까지 포함해 상승한다.

## 변경

### masker.py

삭제:

- `_KOREAN_SURNAMES`
- `_COMMON_NOUN_STOPLIST`
- `_PARTICLE_OR_VERBAL_ENDINGS`
- `_is_likely_korean_name()`
- `_ORDERED`의 `("NAME", NAME_PATTERN)` 엔트리
- `NAME_PATTERN` import 및 `_mask_one`의 `if _cat == "NAME" and not _is_likely_korean_name(raw)` 분기

유지:

- `_mask_one`의 whitelist 강제 치환 루프
- `pre_mask_for_external` / `pre_mask_for_external_many` 시그니처 (`name_whitelist` 파라미터 그대로)
- 구조적 패턴 9종: ADDRESS, ROAD_ADDRESS, CARD, RRN, PHONE, BIZ_NUMBER, ACCOUNT, PASSPORT, EMAIL

docstring의 "10 regex" 표현과 "NAME 은 한국 흔한 성씨 화이트리스트로 false positive 차단" 문구를 현 동작에 맞게 수정한다.

### patterns.py

`NAME_PATTERN` 삭제. masker.py가 유일 소비처다.

### redact.py

로직 변경 없음. `parties` 명시 치환이 이미 이름 마스킹을 담당하고, `pre_mask_for_external`은 구조적 패턴만 적용한다. docstring의 "10 regex" 및 패턴 목록 문구만 수정한다.

### 데이터 흐름 (변경 후)

`analyze.py` -> Information Extract가 `employer_name`/`employee_name` 추출 -> `name_whitelist` -> `pre_mask_for_external_many`가 정확 문자열 치환. 휴리스틱 추측 경로 없음.

## 테스트 영향

| 파일 | 변경 |
|------|------|
| `tests/pii/test_patterns.py` | `test_exactly_10_patterns`를 9로 수정, `test_name_pattern_korean` 삭제 |
| `tests/pii/test_masker.py` | `test_multiple_categories`가 whitelist 없이 NAME 마스킹을 단언 — `name_whitelist` 전달하도록 수정. `test_name_whitelist_dedup_with_regex_name`의 "regex 재발견" 주석/명칭이 무의미해지므로 whitelist 단일 경로 dedup 의미로 정리 |
| `tests/pii/test_masker_many.py` | 변경 없음 |

`test_name_whitelist_*` 단위 테스트는 whitelist 경로 그대로이므로 전부 통과한다.

## 알려진 한계 (이번 범위 밖)

- Information Extract가 추출하지 못한 이름(보증인·증인 등)은 마스킹되지 않는다. 수용된 트레이드오프.
- whitelist는 `str.replace()` 부분 문자열 치환이라 2글자 이름이 다른 단어 안에 포함되면 과치환 가능. 기존 동작이며 Information Extract가 풀네임을 추출하므로 현 범위에서 손대지 않는다.

## 검증 기준

- `uv run pytest backend/tests/pii/` 그린
- `uv run ruff check` / `uv run mypy --strict` 그린
- masker.py에서 하드코딩 이름 리스트 3종과 `_is_likely_korean_name`이 제거됨
- `analyze.py` 변경 없이 동작 (whitelist 경로는 이미 사용 중)
