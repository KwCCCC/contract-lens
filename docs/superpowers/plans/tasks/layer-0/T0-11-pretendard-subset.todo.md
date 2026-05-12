---
name: T0-11-pretendard-subset
layer: 0
spec_refs: [spec-11 §3.5, spec-11 D-2]
depends_on: [T0-10-design-tokens]
status: todo
---

# T0-11 — Pretendard self-host woff2 subset

**Goal:** `frontend/public/fonts/` 에 Pretendard 5 weight (400/500/600/700/800) × Korean+Latin Extended subset (woff2) 영속. `@font-face` declaration 부착 + `font-display: swap`.

## Files

- Create: `scripts/gen-pretendard-subset.sh`, `frontend/public/fonts/Pretendard-{400,500,600,700,800}.woff2`, `frontend/src/globals.css` 에 `@font-face` 추가 (T0-10 의 globals.css 확장)
- Modify: `frontend/src/globals.css`

## Acceptance test

```bash
test -f frontend/public/fonts/Pretendard-400.woff2
test -f frontend/public/fonts/Pretendard-700.woff2
test -f frontend/public/fonts/Pretendard-800.woff2

# 각 woff2 < 200KB (subset 검증, full=900KB+ → subset 효과 확인)
test "$(stat -f%z frontend/public/fonts/Pretendard-400.woff2)" -lt 204800

grep -q "@font-face" frontend/src/globals.css
grep -q "font-display: swap" frontend/src/globals.css
grep -q "Pretendard" frontend/src/globals.css

cd frontend && pnpm dev --port 5174 &
sleep 5
curl -sI http://localhost:5174/fonts/Pretendard-400.woff2 | grep -q "200 OK"
pkill -f vite
```

## DoD

- [ ] G-1: 위 명령 통과
- [ ] G-2: Playwright fixture (T0-14) 가 page 로드 시 `getComputedStyle(document.body).fontFamily` 에 `Pretendard` 포함 확인 (T0-14 에서 합쳐서 검증)
- [ ] G-3: N/A
- [ ] G-4: spec-11 §3.5 의 5 weight 모두 존재 + Korean + Latin Extended subset (`pyftsubset --unicodes='U+AC00-D7AF,U+1100-11FF,U+0020-007F,U+00A0-024F'` 또는 동등)

## Implementation pointer

- spec-11 D-2: Pretendard 단일. 명조/CDN 폐기
- subset 도구: `pyftsubset` (fonttools, `pip install fonttools[woff]`). 또는 prebuilt Pretendard subset 1.3.9 (https://github.com/orioncactus/pretendard/tree/main/packages/pretendard/dist/web/static)
- Pretendard 원본 ttf/otf 는 OFL 라이선스 — `scripts/gen-pretendard-subset.sh` 가 GitHub release 에서 fetch 후 pyftsubset
- 해커톤 timeframe 단축: prebuilt subset woff2 5 weight 를 직접 다운로드해서 `public/fonts/` 에 복사 (스크립트는 idempotent re-fetch 만)
- `@font-face`:
  ```css
  @font-face {
    font-family: 'Pretendard';
    src: url('/fonts/Pretendard-400.woff2') format('woff2');
    font-weight: 400;
    font-style: normal;
    font-display: swap;
  }
  /* 500/600/700/800 동일 패턴 */
  ```
- `body { font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, 'Noto Sans KR', sans-serif; }`
