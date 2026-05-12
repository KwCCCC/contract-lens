---
name: T4-04-tier1-fake
layer: 4
spec_refs: [spec-13 D-4-ε]
depends_on: [T4-02]
status: todo
---

# T4-04 — useTierOneFakeStream + tier1FakeTiming 매트릭스

**Goal:** Tier 1 (cache hit) 시 15초 사실적 진행을 흉내내는 `useTierOneFakeStream.ts` + `tier1FakeTiming.ts` (parsing 22% / extracting 8% / classifying 12% / retrieving 35% / comparing 18% / finalizing 5%).

## Files

- Create: `frontend/src/features/analyze/useTierOneFakeStream.ts`, `frontend/src/features/analyze/tier1FakeTiming.ts`, `frontend/src/features/analyze/__tests__/useTierOneFakeStream.test.tsx`

## Acceptance test

```ts
import { STAGE_RATIO, computeStageTimings } from '../tier1FakeTiming'

test('stage 비율 합 = 1.0', () => {
  const sum = Object.values(STAGE_RATIO).reduce((a, b) => a + b, 0)
  expect(sum).toBeCloseTo(1.0, 5)
})

test('clauses=8 일 때 각 stage ms 합 = 15000', () => {
  const t = computeStageTimings(8, 15000)
  expect(Object.values(t).reduce((a, b) => a + b, 0)).toBe(15000)
})

import { renderHook, act } from '@testing-library/react'
import { useTierOneFakeStream } from '../useTierOneFakeStream'

test('clauses=0 → early return, dispatch 안 함', () => {
  const dispatch = vi.fn()
  renderHook(() => useTierOneFakeStream({ clauses: [], totalMs: 15000, dispatch }))
  expect(dispatch).not.toHaveBeenCalled()
})

test('clauses 자연 순서 dispatch (clause_order asc)', async () => {
  vi.useFakeTimers()
  const dispatch = vi.fn()
  const clauses = [{ id: 'b', clause_order: 2 }, { id: 'a', clause_order: 1 }]
  renderHook(() => useTierOneFakeStream({ clauses, totalMs: 15000, dispatch }))
  await act(async () => vi.runAllTimers())
  const clauseEvents = dispatch.mock.calls.filter(c => c[0].type === 'fake_clause').map(c => c[0].clause.id)
  expect(clauseEvents).toEqual(['a', 'b'])
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: fake timers 안정
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-13 D-4-ε 의 stage 비율 + clauses 자연 순서 + 15초 합

## Implementation pointer

- `STAGE_RATIO = { parsing: 0.22, extracting: 0.08, classifying: 0.12, retrieving: 0.35, comparing: 0.18, finalizing: 0.05 }`
- `computeStageTimings(clauseCount, totalMs)` → `{ parsing: round(0.22*totalMs), ... }`. 합이 totalMs 가 되도록 마지막 stage 에 잔차 흡수
- hook: `useEffect` 에서 setTimeout chain. clauses=0 일 때 `if (!clauses.length) return`
- clauses 는 `clause_order asc` sort 후 retrieving stage 길이 / clauses.length 간격으로 `fake_clause` dispatch
