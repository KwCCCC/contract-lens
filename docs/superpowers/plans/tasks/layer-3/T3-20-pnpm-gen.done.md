---
name: T3-20-pnpm-gen
layer: 3
spec_refs: [spec-12 D-4]
depends_on: [T3-19-openapi-dump]
status: todo
---

# T3-20 — `pnpm gen` (TS 타입 자동 생성)

**Goal:** `frontend/package.json` 의 `scripts.gen` 이 (1) backend openapi dump 실행, (2) `openapi-typescript backend/openapi.json -o src/types/api.d.ts`, (3) `json-schema-to-typescript backend/sse_schema.json -o src/types/sse.d.ts`, (4) `json-schema-to-zod` runtime schema 생성. `predev` / `prebuild` hook 부착으로 누락 방지.

## Files

- Modify: `frontend/package.json` (scripts.gen, predev, prebuild + devDependencies)
- Create: `frontend/scripts/gen-api-types.sh` (backend openapi dump 부분)
- Create: `frontend/src/types/.gitkeep` (생성 디렉토리 보장)
- Create: `frontend/tests/gen/test-gen-script.test.ts` (Vitest)

## Acceptance test

```bash
# tests/gen/test-gen-script.sh (shell-level smoke)
cd frontend
pnpm gen
test -f src/types/api.d.ts && grep -q "paths" src/types/api.d.ts
test -f src/types/sse.d.ts && grep -q "StageEvent" src/types/sse.d.ts
test -f src/types/schemas.ts
```

```typescript
// frontend/tests/gen/test-gen-script.test.ts
import { describe, it, expect } from "vitest";
import fs from "node:fs";

describe("pnpm gen artifacts", () => {
  it("api.d.ts has paths typedef", () => {
    const src = fs.readFileSync("src/types/api.d.ts", "utf8");
    expect(src).toMatch(/export interface paths/);
    expect(src).toMatch(/\/api\/v1\/jobs/);
  });
  it("sse.d.ts has StageEvent union", () => {
    const src = fs.readFileSync("src/types/sse.d.ts", "utf8");
    expect(src).toMatch(/StageEvent/);
  });
  it("schemas.ts has zod parse", () => {
    const src = fs.readFileSync("src/types/schemas.ts", "utf8");
    expect(src).toMatch(/z\.object|z\.discriminatedUnion|z\./);
  });
});
```

## DoD

- [ ] G-1: shell smoke + vitest 통과
- [ ] G-2: backend dump → frontend types 산출 1:1
- [ ] G-3: `pnpm typecheck` 통과 (gen 산출만으로)
- [ ] G-4: spec-12 D-4 의 predev/prebuild hook + gen 명령 4 단계 1:1

## Implementation pointer

- `frontend/package.json` scripts:
  - `"gen": "bash scripts/gen-api-types.sh && openapi-typescript ../backend/openapi.json -o src/types/api.d.ts && json2ts -i ../backend/sse_schema.json -o src/types/sse.d.ts && json-schema-to-zod -i ../backend/openapi.json -o src/types/schemas.ts"`
  - `"predev": "pnpm gen"`
  - `"prebuild": "pnpm gen"`
- `scripts/gen-api-types.sh`:
  ```sh
  set -e
  cd ../backend && uv run python -m app.prebake.openapi_dump
  cd ../frontend
  ```
- devDependencies: `openapi-typescript`, `json-schema-to-typescript`, `json-schema-to-zod`
- git: `src/types/*.d.ts`, `src/types/schemas.ts` 모두 커밋 (drift CI 가 비교)
