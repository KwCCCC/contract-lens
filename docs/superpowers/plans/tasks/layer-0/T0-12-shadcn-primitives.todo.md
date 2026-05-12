---
name: T0-12-shadcn-primitives
layer: 0
spec_refs: [spec-11 §4, spec-11 §5, spec-11 §6]
depends_on: [T0-10-design-tokens]
status: todo
---

# T0-12 — shadcn cli init + 12 primitive + cva variant

**Goal:** shadcn-ui cli init + 12 primitive 추가 — Button / Badge / Card / Accordion / Input / Tabs / Dialog / Toast / Tooltip / Progress / Skeleton / ScrollArea. 소스 ownership 은 `frontend/src/components/ui/*.tsx`. cva variant API 일관.

## Files

- Create: `frontend/components.json` (shadcn config), `frontend/src/components/ui/{button,badge,card,accordion,input,tabs,dialog,toast,tooltip,progress,skeleton,scroll-area}.tsx`, `frontend/src/lib/utils.ts` (`cn` helper)

## Acceptance test

```bash
cd frontend
test -f components.json
for p in button badge card accordion input tabs dialog toast tooltip progress skeleton scroll-area; do
  test -f "src/components/ui/${p}.tsx" || { echo "FAIL: ${p}.tsx"; exit 1; }
done
grep -q "cva(" src/components/ui/button.tsx
grep -q "export.*function cn" src/lib/utils.ts || grep -q "export const cn" src/lib/utils.ts

pnpm typecheck
pnpm build
```

## DoD

- [ ] G-1: 위 명령 통과
- [ ] G-2: `tests/components-ui.test.tsx` (각 primitive render smoke + variant prop) 통과 — T0-14 의 vitest 셋업 후 작성
- [ ] G-3: eslint + typecheck clean, `pnpm format:check` clean
- [ ] G-4: spec-11 §5 의 12 primitive 정확히 존재. spec-11 §6 cva variant API 사용 (Button 의 `variant: 'default'|'destructive'|'outline'|'ghost'` + `size: 'sm'|'default'|'lg'` 등)

## Implementation pointer

- spec-11 §4: shadcn cli init + needed-only add. 명령: `pnpm dlx shadcn-ui@latest init` + `pnpm dlx shadcn-ui@latest add button badge card accordion input tabs dialog toast tooltip progress skeleton scroll-area`
- `components.json`: style=`default`, tailwind.css=`src/globals.css`, tailwind.baseColor=`slate`, aliases=`{components: '@/components', utils: '@/lib/utils'}`, tsx=true, rsc=false
- `src/lib/utils.ts`:
  ```ts
  import { clsx, type ClassValue } from 'clsx';
  import { twMerge } from 'tailwind-merge';
  export function cn(...inputs: ClassValue[]) {
    return twMerge(clsx(inputs));
  }
  ```
- shadcn cli 가 생성한 파일은 그대로 두되, 도메인 변형 (RiskBadge 등) 은 components/ui 위에 별도 파일로 (현재 task 는 primitive 만)
- type scale 9종 (spec-11 §2.5) 는 `tailwind.config.ts` 의 fontSize/fontWeight extends + cva variant 로 (별도 task 미신설, 본 task 에 합침)
