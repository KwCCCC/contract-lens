---
name: T4-26-admin-errors
layer: 4
spec_refs: [spec-14 §5.4]
depends_on: [T4-22]
status: todo
---

# T4-26 — RecentErrors (5분 이내 + error_type, PII 미노출)

**Goal:** `features/admin/RecentErrors.tsx` — since_5min 윈도우 + error_type 만 표시 (메시지 body PII 미노출).

## Files

- Create: `frontend/src/features/admin/RecentErrors.tsx`, `frontend/src/features/admin/__tests__/RecentErrors.test.tsx`

## Acceptance test

```tsx
import { render, screen } from '@testing-library/react'
import { RecentErrors } from '../RecentErrors'

test('error_type 만 노출, message body 표시 안 함', () => {
  const errors = [{ ts: '2026-05-13T10:00:00Z', error_type: 'upstream_unavailable', body_message: '비밀 메시지' }]
  render(<RecentErrors errors={errors} />)
  expect(screen.getByText('upstream_unavailable')).toBeInTheDocument()
  expect(screen.queryByText('비밀 메시지')).toBeNull()
})

test('5분 이상 지난 에러는 표시 안 함 (서버 필터 후 props 받음 가정 + 클라 추가 가드)', () => {
  const old = new Date(Date.now() - 6 * 60 * 1000).toISOString()
  const errors = [{ ts: old, error_type: 'old_err' }]
  render(<RecentErrors errors={errors} />)
  expect(screen.queryByText('old_err')).toBeNull()
})

test('빈 errors → "최근 에러 없음"', () => {
  render(<RecentErrors errors={[]} />)
  expect(screen.getByText(/최근 에러 없음/)).toBeInTheDocument()
})

test('count_by_type 집계 표시', () => {
  const errors = [{ts:'2026-05-13T10:00:00Z',error_type:'a'},{ts:'2026-05-13T10:01:00Z',error_type:'a'},{ts:'2026-05-13T10:02:00Z',error_type:'b'}]
  render(<RecentErrors errors={errors} />)
  expect(screen.getByText(/a × 2/)).toBeInTheDocument()
  expect(screen.getByText(/b × 1/)).toBeInTheDocument()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: 시간 윈도우 가드 (Date.now())
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-14 §5.4 — error_type only, PII 미노출

## Implementation pointer

- props: `errors: Array<{ ts: string; error_type: string; body_message?: string }>` — body_message 는 받더라도 화면 표시 X
- 가드: `const within5min = errors.filter(e => Date.now() - new Date(e.ts).getTime() <= 5 * 60 * 1000)`
- 집계: `const byType = within5min.reduce((m, e) => ({ ...m, [e.error_type]: (m[e.error_type] || 0) + 1 }), {})` → 키 정렬 후 `count` desc
- 빈 상태: "최근 에러 없음"
