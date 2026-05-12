---
name: T4-07-useconfig-samples-report
layer: 4
spec_refs: [spec-12 D-2]
depends_on: [T3-21]
status: todo
---

# T4-07 — useConfig / useSamples / useReport (TanStack Query)

**Goal:** 3 TanStack Query hook + useConfig 의 placeholderData (30MB/100p/5 ext fallback) + retry 2 + staleTime Infinity.

## Files

- Create: `frontend/src/hooks/useConfig.ts`, `frontend/src/hooks/useSamples.ts`, `frontend/src/hooks/useReport.ts`, `frontend/src/hooks/__tests__/hooks.test.tsx`

## Acceptance test

```ts
import { renderHook, waitFor } from '@testing-library/react'
import { useConfig } from '../useConfig'

test('useConfig 첫 렌더 즉시 placeholderData 반환', () => {
  const { result } = renderHook(() => useConfig(), { wrapper: TestProviders })
  expect(result.current.data).toEqual({ maxFileSizeMb: 30, maxPages: 100, allowedExt: ['pdf','docx','hwp','hwpx','jpg'] })
})

test('useConfig retry=2 on 503', async () => {
  fetchSpy.mockRejectedValue(new Error('503'))
  renderHook(() => useConfig(), { wrapper: TestProviders })
  await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(3)) // 1 + 2 retry
})

test('useSamples staleTime Infinity (no refetch on mount)', async () => {
  queryClient.setQueryData(['samples'], [{id:'a'}])
  const { result } = renderHook(() => useSamples(), { wrapper: TestProviders })
  expect(result.current.isLoading).toBe(false)
  expect(fetchSpy).not.toHaveBeenCalled()
})

test('useReport(id) returns cache when set by useAnalyze', () => {
  queryClient.setQueryData(['reports', 'r'], { id: 'r' })
  const { result } = renderHook(() => useReport('r'), { wrapper: TestProviders })
  expect(result.current.data?.id).toBe('r')
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: TanStack Query QueryClientProvider wrapper
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 D-2 의 staleTime Infinity + placeholderData + retry 2 + hardcoded fallback

## Implementation pointer

- `useConfig`: `useQuery({ queryKey: ['config'], queryFn: () => fetch('/api/v1/config').then(r => r.json()), placeholderData: { maxFileSizeMb: 30, ... }, retry: 2, staleTime: Infinity })`
- `useSamples`: 동일 패턴, `['samples']`, fetch `/api/v1/samples`
- `useReport(id)`: `['reports', id]`, fetch `/api/v1/reports/${id}`, `enabled: !!id`
