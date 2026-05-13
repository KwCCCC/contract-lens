# data/seeds — 단계 (1) 형식 합의

spec-15 §11 의 필드 표를 본 디렉토리에 인용한다. Pydantic validator 부착은 Layer 1 (T1-17 seed_loader). 본 단계는 *형식 합의* + 빈 골격만.

## standard.json — 표준 계약 조항

각 entry 의 필드 (spec-15 §11 인용):

| 필드 | 타입 | 비고 |
|---|---|---|
| `id` | str | 안정 식별자 |
| `base_id` | str | 같은 표준의 변형 묶음 (1 base = 정규직/기간제/단시간 3 변형) |
| `contract_type` | Literal["정규직","기간제","단시간"] | base 내 변형 |
| `dimension_keys` | list[str] | 10 dimension 중 1+ |
| `title` | str | 조항 제목 |
| `text` | str | 본문 (마크업 X) |
| `source` | str (URL) | `.go.kr` suffix 강제 (정부 표준만) |

## case.json — 판례

| 필드 | 타입 | 비고 |
|---|---|---|
| `id` | str | |
| `dimension_key` | Literal[10] | |
| `court` | str | 대법원/고등법원/지방법원 |
| `decided_at` | str (YYYY-MM-DD) | |
| `case_no` | str | 사건번호 |
| `summary` | str | 1-3문장 요약 |
| `source` | str (URL) | `.go.kr` 또는 `.or.kr` suffix |

## stat.json — 통계

| 필드 | 타입 | 비고 |
|---|---|---|
| `id` | str | |
| `dimension_key` | Literal[10] | |
| `industry` | str | 산업 분류 |
| `year` | int | |
| `value` | dict | 단위 포함 (예: `{"avg": 8.5, "unit": "시간/주"}`) |
| `source` | str (URL) | |

## samples/ — sample HTML 3건 (narrative 출력 placeholder)

본 단계는 1줄 placeholder 만. Layer 1 T1-25 에서 본문 채움. spec-15 §10.5 narrative 매트릭스 매핑:

- `sample-1-normal.html` — green narrative (정상)
- `sample-2-warn.html` — amber narrative (주의)
- `sample-3-violation.html` — red narrative (위법)

PDF 입력 원본은 `samples/sources/` 에 (별도 단계에서 배치 완료, DECISIONS.md D-01 참조).
