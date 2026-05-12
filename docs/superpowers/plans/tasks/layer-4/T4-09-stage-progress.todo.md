---
name: T4-09-stage-progress
layer: 4
spec_refs: [spec-13 D-4]
depends_on: [T4-02, T4-04]
status: todo
---

# T4-09 — StageProgress (9 stage Vertical Task 패턴)

**Goal:** `features/stage/StageProgress.tsx` + `StageTask.tsx` + `STAGE_LABEL_FALLBACK.ts` — 9 stage Vertical list + 현재 stage 만 expand + Tier 1 분기 라벨 + cancel 비활성.

## Files

- Create: `frontend/src/features/stage/StageProgress.tsx`, `frontend/src/features/stage/StageTask.tsx`, `frontend/src/features/stage/STAGE_LABEL_FALLBACK.ts`, `frontend/src/features/stage/__tests__/StageProgress.test.tsx`

## Acceptance test

```tsx
import { render, screen } from '@testing-library/react'
import { StageProgress } from '../StageProgress'

test('9 stage row 모두 렌더', () => {
  render(<StageProgress state={{ kind: 'tier2_running', stage: 'retrieving' }} />)
  expect(screen.getAllByTestId(/stage-row-/)).toHaveLength(9)
})

test('현재 stage 만 expand', () => {
  render(<StageProgress state={{ kind: 'tier2_running', stage: 'retrieving' }} />)
  expect(screen.getByTestId('stage-row-retrieving')).toHaveAttribute('data-expanded', 'true')
  expect(screen.getByTestId('stage-row-parsing')).toHaveAttribute('data-expanded', 'false')
})

test('Tier 1 fake 분기 라벨', () => {
  render(<StageProgress state={{ kind: 'tier1_fake_stream', stage: 'retrieving' }} />)
  expect(screen.getByText('이미 분석된 결과 확인 중')).toBeInTheDocument()
})

test('STAGE_LABEL_FALLBACK 9 key', () => {
  expect(Object.keys(STAGE_LABEL_FALLBACK)).toHaveLength(9)
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: stage 표 (queued/parsing/extracting/classifying/retrieving/comparing/finalizing/done/error) — 9 stage
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 D-4 의 vertical list `<Task>` 패턴

## Implementation pointer

- `STAGE_LABEL_FALLBACK`: 9 entry. ex: `parsing: '계약서 파싱 중'`, `retrieving: '유사 조항 검색 중'`
- `StageProgress`: stage 순서대로 `<StageTask>` map. `expanded = stage === current`. Tier 1 분기는 props `mode: 'tier1' | 'tier2'`
- `StageTask`: progress(0-1) + label + 시작 시각 표시. expand 시 children 렌더 (T4-10 의 ItemDrilldown 이 retrieving 일 때만)
- cancel 비활성: Tier 1 분기일 때 cancel button disabled
