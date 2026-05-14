# mock_contract — Upstage vs ChatGPT 벤치마크용 합성 근로계약서

복잡한 한국어 근로계약서 PDF 1건 (도장 2 + 사인 2 + 손글씨 특약 3줄 + 표 침범 + 별지) 의 합성 자료. Upstage Document Parse + Information Extract API 와 OpenAI ChatGPT API 의 한국어 OCR/추출 성능 차이를 측정하기 위한 입력.

기존 `backend/seed/sample-1~3` 와 별개. 본 폴더는 self-contained.

## 산출물 구조

| 경로 | 내용 |
| -- | -- |
| `sample-4-complex.html` | HTML 소스 (Playwright 입력) |
| `sample-4-complex-A.pdf` | A 변형 PDF (Pillow 코드로 만든 도장/사인) |
| `sample-4-complex-B.pdf` | B 변형 PDF (외부 도구로 만든 도장/사인) |
| `sample-4-complex.gt.json` | 정답지 (후속 자동 채점 base) |
| `fonts/Gaegu-Regular.ttf` | 한글 손글씨 폰트 (SIL OFL) |
| `fonts/OFL-Gaegu.txt` | 폰트 라이선스 |
| `sources/stamps/A/{company,ceo,ceo-table}.png` | A 변형 도장 (Pillow 자동 생성) |
| `sources/signatures/A/{ceo,employee}.png` | A 변형 사인 (Pillow 자동 생성) |
| `sources/stamps/B/{company,ceo,ceo-table}.png` | B 변형 도장 (외부 도구 다운) |
| `sources/signatures/B/{ceo,employee}.png` | B 변형 사인 (외부 도구 다운) |
| `scripts/gen_stamps.py` | A 변형 자산 생성기 (Pillow) |
| `scripts/render_sample4.py` | Playwright HTML→PDF 렌더 (A/B) |
| `tests/` | pytest 단위 테스트 |

## 사용법

의존성은 `backend/pyproject.toml` 의 dev deps 사용 (Pillow, Playwright, pypdf, pytest).

A 변형 자산 재생성:

```bash
cd backend && uv run python ../mock_contract/scripts/gen_stamps.py
```

A 변형 PDF 재렌더:

```bash
cd backend && uv run python ../mock_contract/scripts/render_sample4.py --variant A
```

B 변형 PDF 재렌더 (외부 자산 다운 후):

```bash
cd backend && uv run python ../mock_contract/scripts/render_sample4.py --variant B
```

테스트:

```bash
cd backend && uv run pytest ../mock_contract/tests/ -v
```

## A/B 두 변형 비교

A 와 B 의 차이는 도장/사인 PNG 의 *생성 방식* 만. HTML/CSS/콘텐츠는 동일.

| 변형 | 도장 출처 | 사인 출처 | 장점 | 단점 |
| -- | -- | -- | -- | -- |
| A | Pillow 코드 (`gen_stamps.py`) | Pillow + Gaegu 폰트 | reproducible, 라이선스 깨끗 | 사인이 정자체 손글씨 폰트라 약간 부자연 |
| B | stampng.com 등 외부 무료 도구 | 손글씨 PNG (대표만, 근로자는 A 재사용) | 도장·대표 사인 시각 자연스러움 | 외부 의존, 사인 1개·도장 1개 A 재사용 (mixed) |

발표 채택본 결정 시 본 README 의 본 절에 사유 메모 추가.

> B 변형 자산 중 stamps 3개 (`company`, `ceo`, `ceo-table`) + `signatures/ceo` 는 외부 도구로 새로 생성. `signatures/employee` 만 시간 제약으로 A 변형 Pillow 산출물과 동일 파일 재사용 (mixed B). 또한 `stamps/B/ceo-table.png` 는 `ceo.png` 와 동일 파일 — CSS `width: 80px` 로 별지 표 셀에 맞게 작게 렌더.

## L3 어려움 강도

- 도장 2개 (회사 직인 회전 5도 + 표 셀 침범 / 대표 인장 회전 -3도 + 사인과 겹침)
- 사인 2개 (대표 + 근로자, 도장과 일부 겹침)
- 손글씨 특약 3줄 (회색지대 — 수습 6개월, 야간수당 별도 협의, 30일 전 통보)
- 별지 임금명세표 (page 2) + 표 셀 도장 침범 1개

## 본 자료 외 보조

- spec: `docs/superpowers/specs/2026-05-14-complex-employment-contract-pdf-design.md`
- plan: `docs/superpowers/plans/2026-05-14-complex-employment-contract-pdf.md`
- 후속 spec (벤치마크 호출 코드 / 자동 채점 / 메트릭) 은 별도 작성 예정
