---
name: T4-22-admin-auth
layer: 4
spec_refs: [spec-14 D-3]
depends_on: [T4-07]
status: todo
---

# T4-22 — AdminAuthGate (token + sessionStorage + X-Admin-Token)

**Goal:** `features/admin/AdminAuthGate.tsx` 토큰 입력 + sessionStorage 저장 + X-Admin-Token 부착 + 401 응답 시 게이트 reset.

## Files

- Create: `frontend/src/features/admin/AdminAuthGate.tsx`, `frontend/src/features/admin/adminFetch.ts`, `frontend/src/features/admin/__tests__/AdminAuthGate.test.tsx`

## Acceptance test

```tsx
import { render, screen, fireEvent } from '@testing-library/react'
import { AdminAuthGate } from '../AdminAuthGate'

test('sessionStorage 토큰 없으면 입력 폼 표시', () => {
  sessionStorage.clear()
  render(<AdminAuthGate><div>protected</div></AdminAuthGate>)
  expect(screen.getByLabelText(/토큰/)).toBeInTheDocument()
  expect(screen.queryByText('protected')).toBeNull()
})

test('토큰 입력 → 자식 렌더 + sessionStorage 저장', () => {
  sessionStorage.clear()
  render(<AdminAuthGate><div>protected</div></AdminAuthGate>)
  fireEvent.change(screen.getByLabelText(/토큰/), { target: { value: 'abc' } })
  fireEvent.click(screen.getByRole('button', { name: /확인/ }))
  expect(sessionStorage.getItem('admin_token')).toBe('abc')
  expect(screen.getByText('protected')).toBeInTheDocument()
})

import { adminFetch } from '../adminFetch'

test('adminFetch X-Admin-Token 헤더 부착', async () => {
  sessionStorage.setItem('admin_token', 'tk')
  await adminFetch('/api/v1/admin/stats')
  expect(fetchSpy).toHaveBeenCalledWith('/api/v1/admin/stats', expect.objectContaining({ headers: expect.objectContaining({ 'X-Admin-Token': 'tk' }) }))
})

test('401 → token 제거 + 게이트 reset', async () => {
  sessionStorage.setItem('admin_token', 'bad')
  fetchSpy.mockResolvedValue({ status: 401 })
  await expect(adminFetch('/api/v1/admin/stats')).rejects.toThrow()
  expect(sessionStorage.getItem('admin_token')).toBeNull()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: sessionStorage 안정 (page reload 시 토큰 유지)
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-14 D-3 의 토큰 + X-Admin-Token + 401 reset

## Implementation pointer

- `AdminAuthGate({children})`: `const [token, setToken] = useState(() => sessionStorage.getItem('admin_token'))` → `if (!token) return <TokenForm onSubmit={t => { sessionStorage.setItem('admin_token', t); setToken(t) }} />` else `children`
- `adminFetch(url, init)`: `fetch(url, { ...init, headers: { ...init?.headers, 'X-Admin-Token': sessionStorage.getItem('admin_token') ?? '' } })`. response.status === 401 → `sessionStorage.removeItem('admin_token')` + `window.dispatchEvent(new Event('admin-auth-reset'))` + throw
- `AdminAuthGate` 가 `admin-auth-reset` 이벤트 listener → setToken(null)
