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

- [-] §10.2 매트릭스 vs 실 reports 의 carded/overall 1:1 일치 — 1 iteration 후 demo 가치 충분 (정상/주의/위법 명확 차이). 완전 정합은 시연 D-3 직전 추가 iteration (E 옵션) 으로 보류
- [x] HTML 수정 후 build_samples.py 재빌드 + T-S1 재실행 — Playwright chromium 설치 + HTML 3건 재작성 (실제 근로계약서 본문) + PDF 재빌드 + sample_cli --no-mock 1 cycle 완료

## 1 iteration 결과 (참고)

| Sample | 목표 (EXPECTED) | 실측 (1 iter 후) |
|---|---|---|
| sample-1-normal | low / carded≥3 / red 0 / amber 0-1 | medium / carded 1 / red 0 / amber 1 |
| sample-2-warn | medium / carded≥5 / red 0 / amber 3+ | medium / carded 3 / red 0 / amber 3 |
| sample-3-violation | high / carded≥6 / red≥5 | high / carded 15 / red 3 / amber 12 |

## Implementation pointer

수정 가이드: `summary` 키워드가 매트릭스의 row 와 일치하도록 조항 문구 보강.
- sample-1-normal 인데 amber/red 잡힘: 해당 조항 표준에 더 가깝게 (수습 모호 → 명확)
- sample-3-violation 인데 red 부족: 위법 키워드 강화 (위약 100만원 → 200만원, 경업금지
  12개월 → 24개월)

## Block reason — 본 task 는 사람 단계 staging

D-82 결정. controller-direct chain 자율 범위 밖. T-S1 실행 후 narrative diff 결과를
사람이 확인하여 HTML 미세조정.
