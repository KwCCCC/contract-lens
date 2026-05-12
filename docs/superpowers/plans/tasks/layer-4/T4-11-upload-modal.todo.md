---
name: T4-11-upload-modal
layer: 4
spec_refs: [spec-12 §3.7, spec-13 §15.4]
depends_on: [T4-06, T4-08]
status: todo
---

# T4-11 — UploadModal (multipart + double-submit + client-side 검증)

**Goal:** `features/upload/UploadModal.tsx` — multipart submit + isSubmitting + AbortController + unmount cleanup 3중 방어 + 30MB/100p/5 ext client-side 검증 + ProblemDetails 분기 표시.

## Files

- Create: `frontend/src/features/upload/UploadModal.tsx`, `frontend/src/features/upload/__tests__/UploadModal.test.tsx`

## Acceptance test

```tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { UploadModal } from '../UploadModal'

test('30MB 초과 파일 → 클라이언트 검증 메시지', async () => {
  render(<UploadModal open={true} onSubmit={() => {}} />)
  const big = new File([new Uint8Array(31 * 1024 * 1024)], 'x.pdf', { type: 'application/pdf' })
  fireEvent.change(screen.getByTestId('file-input'), { target: { files: [big] } })
  expect(await screen.findByText(/30MB/)).toBeInTheDocument()
})

test('허용 확장자 외 → 검증 메시지', () => {
  render(<UploadModal open={true} onSubmit={() => {}} />)
  const f = new File([''], 'x.txt', { type: 'text/plain' })
  fireEvent.change(screen.getByTestId('file-input'), { target: { files: [f] } })
  expect(screen.getByText(/허용되지 않는 확장자/)).toBeInTheDocument()
})

test('double-submit 시 두번째 fetch 무시', async () => {
  const onSubmit = vi.fn().mockImplementation(() => new Promise(() => {}))
  render(<UploadModal open={true} onSubmit={onSubmit} />)
  const btn = screen.getByRole('button', { name: /업로드/ })
  fireEvent.click(btn); fireEvent.click(btn)
  await waitFor(() => expect(onSubmit).toHaveBeenCalledTimes(1))
})

test('ProblemDetails 응답 → resolveFallback 메시지 표시', async () => {
  const onSubmit = vi.fn().mockRejectedValue({ type: 'pdf_password_protected', title: '비밀번호 보호된 PDF' })
  render(<UploadModal open={true} onSubmit={onSubmit} />)
  fireEvent.click(screen.getByRole('button', { name: /업로드/ }))
  expect(await screen.findByText('비밀번호 보호된 PDF')).toBeInTheDocument()
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: isSubmitting + AbortController + cleanup 3중
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 §3.7 + spec-13 §15.4

## Implementation pointer

- `UploadModal({open, onSubmit})`: useConfig 의 limit 사용 (fallback 30MB/100p/5ext)
- 검증: `file.size > maxBytes` || `!allowedExt.includes(ext)` → error state 표시, submit 차단
- submit handler: `if (isSubmittingRef.current) return; set true; abortRef = new AbortController(); await onSubmit(file, abortRef.signal); finally set false`
- unmount: `useEffect(() => () => abortRef.current?.abort(), [])`
- error: ProblemDetails catch → `resolveFallback(problem)` 메시지 표시
