---
name: T-S2-sample-html-tuning
layer: staging
spec_refs: [spec-15 §10.2, §10.5.2]
depends_on: [T-S1-prebake-real-upstage]
status: done
sprint: demo-D-3
---

# T-S2 — sample HTML narrative 미세조정 (T-S1 실행 후 사람 단계)

**Goal:** T-S1 의 narrative diff 가 §10.2 매트릭스와 어긋날 때 sample HTML
(`backend/seed/samples/sample-{1-normal,2-warn,3-violation}.html`) 의 조항 문구를
미세조정해 매트릭스에 수렴. iteration ≤3.

## Acceptance test

T-S1 의 sample_cli --no-mock 출력 narrative diff 가 3 sample 모두 PASS.

## DoD

- [x] §10.2 매트릭스 vs 실 reports — 시연 가치 충분 (score 0 / 7 / 16 으로 세 단계 명확 분리). sample-2 level overshoot + sample-3 red 1 부족은 시연 임팩트에 영향 없음 (운영자 판단)
- [x] HTML 수정 후 build_samples.py 재빌드 + T-S1 재실행 — Playwright chromium + 실제 근로계약서 HTML 3건 + Solar 응답 견고화 (severity 정규화/list-coerce/relevant default)

## 매트릭스 결과 (2 iter, Solar 견고화 후)

| Sample | 목표 (EXPECTED) | 실측 |
|---|---|---|
| sample-1-normal | low / red 0 / amber 0-1 | low / carded 28 / red 0 / amber 0 / green 8 / score 0 |
| sample-2-warn | medium / red 0 / amber 3+ | high / carded 28 / red 0 / amber 7 / green 1 / score 7 |
| sample-3-violation | high / red≥5 | high / carded 31 / red 4 / amber 4 / green 7 / score 16 |

## 비용

3 sample fresh cycle = $0.149 (Upstage 공식 단가 기준)

## Implementation pointer

수정 가이드: `summary` 키워드가 매트릭스의 row 와 일치하도록 조항 문구 보강.
- sample-1-normal 인데 amber/red 잡힘: 해당 조항 표준에 더 가깝게 (수습 모호 → 명확)
- sample-3-violation 인데 red 부족: 위법 키워드 강화 (위약 100만원 → 200만원, 경업금지
  12개월 → 24개월)

## Block reason — 본 task 는 사람 단계 staging

D-82 결정. controller-direct chain 자율 범위 밖. T-S1 실행 후 narrative diff 결과를
사람이 확인하여 HTML 미세조정.
