---
name: T4-08-error-fallbacks
layer: 4
spec_refs: [spec-12 D-4]
depends_on: [T3-01]
status: todo
---

# T4-08 — error-fallbacks 9종 메시지 매핑

**Goal:** `lib/error-fallbacks.ts` — RFC 7807 ProblemDetails `title` 우선, fallback 매핑 9종 (file_too_large / invalid_extension / pdf_password_protected / parse_failed / analysis_no_clauses / upstream_unavailable / rate_limited / forbidden_admin / unknown).

## Files

- Create: `frontend/src/lib/error-fallbacks.ts`, `frontend/src/lib/__tests__/error-fallbacks.test.ts`

## Acceptance test

```ts
import { resolveFallback, FALLBACKS } from '../error-fallbacks'

test('9종 type code 모두 매핑 존재', () => {
  const codes = ['file_too_large','invalid_extension','pdf_password_protected','parse_failed','analysis_no_clauses','upstream_unavailable','rate_limited','forbidden_admin','unknown']
  for (const c of codes) expect(FALLBACKS[c]).toBeDefined()
})

test('server title 우선', () => {
  const r = resolveFallback({ type: 'file_too_large', title: '커스텀 제목' })
  expect(r.title).toBe('커스텀 제목')
})

test('title 없을 때 fallback', () => {
  const r = resolveFallback({ type: 'file_too_large' })
  expect(r.title).toBe(FALLBACKS['file_too_large'].title)
})

test('unknown type → unknown fallback', () => {
  const r = resolveFallback({ type: 'nonsense' })
  expect(r.title).toBe(FALLBACKS['unknown'].title)
})
```

## DoD

- [ ] G-1: 4 test 통과
- [ ] G-2: snapshot 으로 9 메시지 stable
- [ ] G-3: typecheck/lint clean
- [ ] G-4: spec-12 D-4 의 9종 ↔ 매핑 1:1

## Implementation pointer

- `FALLBACKS: Record<string, { title: string; detail?: string; actionLabel?: string }>` — 9 keys
- `resolveFallback(problem)`: `{ title: problem.title ?? FALLBACKS[problem.type]?.title ?? FALLBACKS.unknown.title, detail: problem.detail ?? FALLBACKS[problem.type]?.detail }`
- 메시지 톤: 한국어, 사용자 친화. 예: file_too_large = "파일이 30MB 를 초과합니다"
