# 새 세션 (옵션 B 단일 hybrid controller) 진입 가이드

본 문서는 사용자가 옵션 B (단일 hybrid controller-direct) 채택 후 새 Claude Code 세션이 잔여 작업을 인계받기 위한 단일 진실 source. 본 controller (이전 세션) 는 본 인계 후 종료.

## 현재 상태 (2026-05-13 wt-controller 세션 2 인계 시점)

| Layer | done | claimed | todo | 비고 |
|---|---:|---:|---:|---|
| L0 | 18 | 0 | 0 | **완료** |
| L1 | 17 | 0 | 8 | T1-18~T1-25 잔여 |
| L2 | 0 | 0 | 21 | claimable 의존 = L1 산출 일부 후 |
| L3 | 1 | 0 | 22 | T3-03 done |
| L4 | 0 | 0 | 34 | |
| **합계** | **36** | **0** | **85** | |

활성 worker 없음. stale 없음. 모든 작업 main 반영 + 모든 worktree 정리됨.

본 세션 (wt-controller 세션 2, 2026-05-13) 처리: T1-09, T1-10, T1-11, T1-12, T1-13, T1-17 = 6 task. Tier 2 결정 2건 추가 (D-16 T1-12 phase-1 완화, D-17 T1-17 dimension alias `wage`→`wage_weekly_rest`).

다음 세션 처리 추천 순서:
1. T1-18-domain-indexer (chromadb PersistentClient, standard row dimension 복제 + base_id metadata 운반, 3 collection). 주의: acceptance test 가 `dimension_keys=['wage', 'overtime']` 사용 — D-17 의 alias 에 `'overtime' -> 'overtime_premium'` 추가 필요 (D-18 격).
2. T1-19-domain-retrieval-post (post-filter / RRF — spec-9 §1.2 참조)
3. T1-20-bm25-lifespan (BM25 lifespan + warmup)
4. T1-21-prebake-cli-stub
5. T1-22~T1-24 (seed 실데이터 standards/cases/stats JSON)
6. T1-25-sample-html-draft (narrative 본문 — D-01 매핑)

L1 done 시점 = L2 claimable. L2 = pipeline + comparison core, 21 task.

## 새 세션 진입 절차

### 1. 인계 단계 (5분)

본 문서 + `docs/superpowers/plans/INDEX.md` + `docs/superpowers/plans/DECISIONS.md` (D-01~D-15) + `CLAUDE.md` §10 (Worker mode 가이드) 로드.

### 2. 진행 모드 = hybrid controller-direct

새 세션은 **단일 controller** 로서 모든 잔여 task 처리. worker dispatch 안 함. 흐름:

```
loop:
  task = scripts/next-task.sh        # cross-layer claimable 1개
  if no task: break
  git mv <task>.todo.md <task>.claimed.wt-controller.md
  git commit
  spec_refs 정독 → TDD → DoD 4 게이트 → commit
  scripts/release-task.sh <task> wt-controller done
```

본 controller (이전 세션) 가 T0-01~06, 17, 18 처리한 흐름과 동일.

### 3. spec 정합 사전 patch (옵션 B 의 핵심 가치)

worker block 사례 (D-08 PRAGMA / D-09 SSOT) 가 plan-step-2 task 본문의 정확성 부족에서 옴. 새 세션은 task 잡기 전에 spec_refs 미리 grep + 본문 정합 확인 후 implement. 불일치 발견 시 **그 자리에서 task 본문 patch + DECISIONS.md D-NN 추가 후 implement** (worker 처럼 block 안 함).

### 4. 컨텍스트 폭주 시 인계

새 세션도 ~10-15 task 후 토큰 부담. 인계 시점:
- 본 `HANDOFF.md` 갱신 (진행 상태 + 마지막 task 번호)
- 메모리 (`l0-execution-progress.md` 또는 새 `l1-execution-progress.md`) 갱신
- 다음 세션이 본 가이드 그대로 인계받음

## 인프라 기준점

### 환경
- macOS, uv 0.10.6, pnpm 9.15.9, node 25.9.0, Python 3.12.12, git init main
- `backend/.env` = 4 키 (UPSTAGE_API_KEY=up_CVJsDk2kC7rAEECqOPY2oItlzw3Qd 등) 이미 배치
- `data/seeds/samples/sources/sample-{1,2,3}-{normal,warn,violation}.pdf` 3건 배치 (HTML→Chrome headless 변환)

### Tier 2 결정 누적 (D-01~D-15, `DECISIONS.md`)
- D-01 sample 매핑 (정규직/단시간/외주위장)
- D-02 LibreOffice 미설치 (HWP 시연 보류)
- D-03 shellcheck 미설치
- D-04 Upstage cap 변수명 `_CAP`
- D-05 M-4 batch boundary 폐기 (cross-layer DAG)
- D-06 M-4 cap 폐기 (운영자 판단)
- D-07 spec-11 토큰 scale 확장 (cta 5단계, ink 7단계)
- D-08 T0-07 PRAGMA foreign_keys 게이트 제외 (connection-scoped)
- D-09 T0-06 JobStage 보정 + T1-16/T3-04 재발행 (spec-15 §4 / spec-10 §5.1.1 SSOT)
- D-10 Pretendard subset 원본 = pretendard-std (KS X 1001 2350 음절)
- D-11 T3-03 CORS allow_headers/expose_headers task body 우선
- D-12 T0-09 GET /config 4 필드 = task body (allowed_extensions + api_base_prefix)
- D-13 Alembic 0001 jobstage enum patch (D-09 후속) + backend/data 경로 root 화
- D-14 T0-14 playwright baseURL = 4173 (vite preview 정합)
- D-15 T0-15 ci.yml = 5 base job (openapi-drift/e2e 는 후속 task)
- D-16 T1-12 phase-1 validate 완화 (header 검사 → non-empty + not-%PDF, stub bytes 친화)
- D-17 T1-17 dimension_keys alias `wage`→`wage_weekly_rest` 도입 (T1-18 에서 `overtime` 추가 예상)

### DoD 4 게이트
- G-1 acceptance (task 의 Acceptance test 직접 실행)
- G-2 unit (`uv run pytest tests/test_*.py -v` / `pnpm test`)
- G-3 lint+type (`uv run ruff check src/ tests/ && uv run mypy --strict src/ tests/` / `pnpm lint && pnpm typecheck`)
- G-4 spec checklist (task 본문 G-4 항목)

### Git 룰
- Co-Authored-By: Claude / Generated with Claude Code 푸터 절대 금지 (CLAUDE.md §1, §7)
- 이모지 절대 금지 (§5)
- commit 메시지 = `feat(<task>): <한 줄>` 또는 `chore(tasks): claim/done <task>`

### 핵심 스크립트
- `scripts/next-task.sh` — cross-layer next claimable 1개 출력
- `scripts/spawn-worktree.sh <task> <worker>` — claim + worktree 생성 (worker 모드용)
- `scripts/release-task.sh <task> <worker> done|block "<reason>"` — claimed → done/blocked rename + commit
- `scripts/finish-task.sh <task> <worker> done` — worktree 안에서 main rebase + ff merge + worktree 정리 (worker 모드 chain 종료용)
- `scripts/verify-task.sh layer-N` — layer DoD 일괄 검증

## 마감

- D-2 = 2026-05-15 (제출). 인계 시점 = 2026-05-13 ~10:00 UTC. 남은 시간 ~48h
- 잔여 101 task. controller-direct sequential 평균 5-7분/task = 8-12h 실작업 + 컨텍스트 인계 overhead 2-3h = 10-15h 총
- 마감 안전 마진 충분
