# 계약돋보기 — Plan Index

연고전 AI 해커톤 Business Track 출품작. 제출 마감 2026-05-15. 본 INDEX 는 14 spec 마감 직후 `superpowers:writing-plans` 결과물의 단일 진입점.

## 메타 결정 (2026-05-12 합의, 재논의 금지)

| # | 항목 | 결정 |
|---|---|---|
| M-1 | Plan 분할 단위 | **B (Layer 별 + INDEX)** — `plans/INDEX.md` + `plan-layer-0~4.md`. spec INDEX 와 동일 mental model |
| M-2 | Task 단위 | **C+B 하이브리드** — 행위/기능 vertical slice (C) 주력 + 인프라/뼈대 (B) 보조 |
| M-3 | DoD | **D 멀티 게이트** — task 별 (i) failing acceptance test 통과 / (ii) unit test 모두 통과 / (iii) mypy strict + ruff + eslint clean / (iv) spec checklist lint. UI task 는 + Playwright 스크린샷 |
| M-4 | 의존성 | **C Hybrid** — Layer outer (0→1→2→3→4 batch boundary) + 동일 layer 내 task `depends_on:` DAG. 최대 worktree 동시 3개 |
| M-5 | Task 할당 | **β atomic rename work queue** — `tasks/T*.todo.md` → `mv T*.claimed.wt-α.md` → `mv T*.done.md`. DECISIONS.md (Tier 2) + `.blocked.md` 파일 body (Tier 3/4) 가 사용자 체크포인트 채널 |

### M-4 세부 (Layer outer 의존)

Layer N 의 *모든* task 가 done.md 진입한 뒤에만 Layer N+1 의 todo.md 가 claimable. 워크트리는 layer 종료 후 일괄 정리 (`gw` helper 미사용, repo 가 `genlab-tools` 가 아니므로 직접 `git worktree`). 최대 동시 worktree 3개 (CPU/RAM 보호).

### M-5 세부 (atomic rename)

- 상태 = 파일명: `T01-foo.todo.md` / `T01-foo.claimed.wt-α.md` / `T01-foo.done.md` / `T01-foo.blocked.md`
- `claim` = `git mv T01-foo.todo.md T01-foo.claimed.wt-<id>.md` (race = git index 보호)
- `release` = `git mv T01-foo.claimed.wt-<id>.md T01-foo.done.md` + 본 행 INDEX status `[x]` 갱신
- `block` = `git mv T01-foo.claimed.*.md T01-foo.blocked.md` + body 에 사유 (Tier 3/4 사용자 체크포인트 자동 발동)

### Tier 1~4 자율 결정 분기

| Tier | 정의 | 처리 |
|---|---|---|
| 1 | spec 안에 닫혀 있는 결정 | 자율 실행, 기록 없음 |
| 2 | spec 사이 정합 영향 + 일반화 가능 | `DECISIONS.md` 누적 (저장만) |
| 3 | spec 의 본문 갱신 필요 또는 충돌 | `.blocked.md` body 에 사유 + 사용자 호출 |
| 4 | 마감/scope 영향 | `.blocked.md` body 에 사유 + 즉시 호출 |

## Layer 진행 상태

| Layer | 파일 | Scope | Status |
|---|---|---|---|
| 0 | `plan-layer-0.md` | Foundation — scaffold + DB + design-system + test infra | [ ] |
| 1 | `plan-layer-1.md` | Core libs (stateless) — PII + Upstage + domain schema + cache + seed 실데이터 | [ ] |
| 2 | `plan-layer-2.md` | Pipeline + comparison — orchestration + Hybrid Retrieval + prebake | [ ] |
| 3 | `plan-layer-3.md` | API + observability — endpoint + admin | [ ] |
| 4 | `plan-layer-4.md` | Frontend + demo — page + interaction + admin SPA + E2E | [ ] |

각 layer 파일 = 해당 layer 의 (1) goal · (2) 포함 spec · (3) 산출 디렉토리 트리 · (4) task 목록 (T*-* ID + 1줄 설명 + spec_refs + depends_on) · (5) layer DoD · (6) 후속 Layer 진입 조건.

## Plan 단계 진입 절차 (5 step)

1. **본 INDEX + plan-layer-0~4.md 5 파일 작성** — *현재 단계*
2. **`tasks/T*-*.todo.md` 일괄 생성** — Layer 별 디렉토리 (`tasks/layer-0/` … `tasks/layer-4/`), task 단위 frontmatter (`spec_refs`, `depends_on`, `dod_checklist`, `acceptance_test`)
3. **`scripts/`** —
   - `scripts/verify-task.sh` (DoD 게이트 4종 일괄 실행: ruff + mypy + pytest + spec lint)
   - `scripts/advance-layer.sh` (현 layer 의 모든 task done 검증 후 다음 layer 의 todo 게이트 해제)
   - `scripts/spawn-worktree.sh` (`git worktree add ../upstage-hakathon-wt-<id> -b wt-<id>/<task>` + `.env` symlink)
   - `scripts/release-task.sh` (`git mv claimed → done` + INDEX status patch)
4. **사용자 자료 요청** —
   - `.env`: `UPSTAGE_API_KEY` (필수) + `ADMIN_TOKEN` (필수, admin 대시보드) + `LAWSEARCH_API_KEY` (작업 시점 단계 1 용) + `LIBREOFFICE_PATH` (필수)
   - sample PDF 3건 (정규직 정상 / 정규직 주의 / 정규직 위법) — spec-15 §10.5 narrative 매트릭스 매핑
5. **자율 워크트리 실행 시작** — 최대 3 동시. Tier 1·2 자율, Tier 3·4 = `.blocked.md` 의 사용자 체크포인트

## 디렉토리 트리 (산출 예정)

```
docs/superpowers/plans/
  INDEX.md                       # 본 파일
  DECISIONS.md                   # Tier 2 자율 결정 누적 (2단계에서 생성)
  plan-layer-0.md
  plan-layer-1.md
  plan-layer-2.md
  plan-layer-3.md
  plan-layer-4.md
  tasks/
    layer-0/
      T0-01-uv-pnpm-scaffold.todo.md
      …
    layer-1/ …
    layer-2/ …
    layer-3/ …
    layer-4/ …

scripts/
  verify-task.sh
  advance-layer.sh
  spawn-worktree.sh
  release-task.sh
```

## 단일 진실 공급원 (SSOT) 우선순위

1. **본 INDEX** = layer 흐름 + 메타 결정 + plan 단계 절차
2. **plan-layer-N.md** = 해당 layer 의 task 목록 + DoD + spec_refs 매핑
3. **tasks/layer-N/T*.todo.md** = task 단위 acceptance test + DoD checklist + 의존 task ID (2단계에서 생성)
4. **DECISIONS.md** = 자율 실행 중 발생한 Tier 2 결정 누적
5. **specs/INDEX.md + spec-*.md** = 정합 단일 출처. plan 의 진술과 spec 이 충돌하면 spec 가 우선

## Task ID 규칙

- 형식: `T<layer>-<seq>-<kebab-case-slug>` (예: `T0-01-uv-pnpm-scaffold`, `T2-13-report-assembly`)
- `seq` 는 layer 내 plan 작성 순서 (의존 그래프와 일치하지 않을 수 있음, `depends_on:` frontmatter 가 진실)
- slug 는 산출물의 핵심 명사 1-3 단어

## 외부 자료 (참조)

- `docs/superpowers/specs/INDEX.md` — 14 spec 마감 + P3 사이클 1-15 done
- `docs/contract-magnifier-proposal.pdf` — 기획서 원안
- `docs/superpowers/meeting-prep/2026-05-11-brainstorming-notes.md`
- `demo/index.html` — UI baseline (spec-13 진입 시 reference, 최종 산출은 이 수준 이상)
- 기존 메모리: `spec-sync-and-plan-entry`, `contract-magnifier-pivot`
