# 계약돋보기 — 해커톤 레포 컨텍스트

이 레포는 연고전 AI 해커톤 Business Track 출품작 **계약돋보기**의 기획·설계·프로토타입을 담는다.

---

## 1. 프로젝트 정의

- **목적**: 사용자가 업로드한 계약서를 (1) 정부 표준계약서, (2) 같은 업종 익명 계약 통계, (3) 판례 DB와 비교해 **차이점**을 30초 안에 리포트로 제공
- **핵심 포지셔닝**: "위법 여부" 같은 법률 판단을 직접 내리지 않고 **비교 사실만 제공** → 변호사법(§109) 회피, 우려 조항은 제휴 변호사 유료 상담으로 연결
- **타깃**: 변호사 자문은 부담스럽지만 계약 빈도는 높은 소상공인·자영업자(약 730만 명), 신규 임차인·근로자, 가맹 희망자
- **산출물**:
  1. 해커톤 기획서 (현재 초안: `docs/contract-magnifier-proposal.pdf`)
  2. 작동하는 데모/프로토타입
- **현재 단계**: 새 아이디어 확정 직후. Brainstorming부터 다시 진행 예정

---

## 2. 단일 진실 공급원 (SSOT)

- 현 단계 기획 원안: `docs/contract-magnifier-proposal.pdf` (팀 제출 기획서)
- Brainstorming/Spec/Plan 결과물은 `docs/superpowers/{specs,plans}/`에 작성 (디렉토리는 작업 시 생성)
- 결정 변경 시 spec/plan을 먼저 갱신한 뒤 그에 맞춰 작업

---

## 3. 작업 흐름

해커톤 스킬 체인:

1. **Brainstorming** (`superpowers:brainstorming`) — 다음 단계. 기획서 원안 기반으로 아이디어 구체화
2. **Writing Plans** (`superpowers:writing-plans`)
3. **Executing Plans** (`superpowers:executing-plans`)
4. 검증·완료 (`superpowers:verification-before-completion`)

---

## 4. Legacy

이전 아이디어(전세닥터) 자료는 `docs/legacy/jeonse-doctor/`로 이관됨. 참고용으로만 사용. 도메인 지식·검증 룰은 새 아이디어에 직접 매핑되지 않으나, Upstage 4종 API 파이프라인 구조와 진단 카드 UX 패턴은 차용 가능.

---

## 5. 한국어 / 톤 / 이모지

- 모든 응답·문서·코드 주석은 **한국어** 우선
- **이모지 절대 금지** — 문서·코드·커밋 메시지·PR 본문 모두. 체크/상태 표시는 텍스트로 (`v`/`x`, `OK`/`FAIL`, `[x]`/`[ ]`)
- 서론·요약·진행 메타 정보 생략. 짧고 직접적으로
- 사용자 강점 영역(Python/FastAPI/Pydantic) 외 새 기술 도입 시 "개념 → 옵션(trade-off) → 권장 → 결정" 순서 준수

---

## 6. 산출물 작성 규칙

- 코드/문서/스펙에 작업 시점 메타 정보 금지: "본 PR에서 함께 처리", "이번 세션에서 결정", "T6에서 작성", "Phase 1 완료" 등 작업 단위 마커는 커밋 메시지/PR 본문/이슈로
- 항목 제거·통합 시 transitional 주석·자리표시 메모 남기지 않음
- 코드 주석은 기본값 "안 쓴다". WHY가 비자명할 때만 한 줄

---

## 7. Git 규칙

- 커밋 메시지에 `Co-Authored-By: Claude ...` **절대 포함 금지**
- `Generated with Claude Code` 등 자동 생성 푸터 **금지**
- PR 본문도 동일
- 작은 단위로 커밋. amending 대신 새 커밋 선호
- `.env`, 민감 자료는 절대 커밋 금지 (`.gitignore`)

---

## 8. Upstage API / 보안

- **API 키**는 `.env`에서만 (저장소 커밋 금지)
- **샘플 계약서**는 개인정보 마스킹 후 활용. 본인 자료 사용 시 주소·주민번호 뒷자리·실명 redact

### Upstage API 엔드포인트 (기획서 기준 활용 예정)

| API | 엔드포인트 | 본 서비스 역할 |
|-----|-----------|---------------|
| Document Parse | `POST https://api.upstage.ai/v1/document-digitization` | 한국 계약서 표·도장·손글씨 특약·다중 페이지 구조 보존 파싱 |
| Information Extract | `POST https://api.upstage.ai/v1/information-extraction` | 계약 종류별 스키마(임대인·임차인·보증금·갱신·위약금·관할법원 등)로 정형 추출 |
| Solar Pro 3 | `POST https://api.upstage.ai/v1` (OpenAI 호환) | 추출 조항을 표준 조항·판례와 의미 매칭, 한국어 해설 생성 |
| Document Classify | `POST https://api.upstage.ai/v1/document-classification` | (옵션) 계약 종류 자동 분류 — brainstorming에서 활용 여부 결정 |

---

## 9. 외부 자료 (참조)

- Upstage Console docs: https://console.upstage.ai/docs
- Upstage API for-agents raw: https://console.upstage.ai/api/docs/for-agents/raw
- 국토부·고용부·공정위 표준계약서 — 구체 URL은 brainstorming 단계에서 확정
- 판례 DB(케이스노트, 국가법령정보센터 등) — 활용 가능성 brainstorming에서 검토

---

## 10. Worker mode (worktree 자율 실행)

본 repo 는 plan step 5 의 자율 워크트리 실행 모드. **사용자가 터미널 N개에서 `cd /Users/kwcheon/upstage-hakathon && claude` 후 동일 프롬프트 1줄 입력**. 각 claude 인스턴스가 자동으로 worker 가 됨.

### Worker 진입 프롬프트 (사용자가 보내는 한 줄, 매번 동일)

```
WORKER. chain mode. CLAUDE.md §10 따라 자율 진행.
```

### Worker 가 자동 실행할 첫 시퀀스 (위 프롬프트 받자마자)

1. **claim + worktree 생성**: `bash scripts/spawn-worker.sh` → JSON `{"worker":"wt-XXX","task":"T?-NN-slug","worktree":"/Users/kwcheon/upstage-hakathon-wt-XXX"}` 받음. claimable 없으면 "더 이상 처리할 task 없음" 보고 후 종료.
2. **worktree 진입**: 받은 worktree 경로로 `cd <worktree>` (Bash tool 의 cwd 가 이 명령 이후 영속).
3. 이후 모든 작업은 그 worktree 안에서.

### Worker chain 자율 흐름 (한 worker = 여러 task 처리)

각 task 사이클:

1. **task 파일 로드** — claim 파일 `docs/superpowers/plans/tasks/layer-N/<task>.claimed.<worker>.md`. frontmatter `spec_refs` + Goal/Files/Acceptance test/DoD/Implementation pointer 정독
2. **spec_refs 읽기** — `docs/superpowers/specs/spec-N-*.md` 의 인용 § 만 Read
3. **G-0 spec-sync (claim-time pre-check)** — spec_refs 인용 § 의 핵심 컨트랙트 (class 명·field·signature·discriminator 등) vs task body 의 Acceptance test/Implementation pointer 가 1:1 인지 diff. 불일치 시:
   - SSOT = spec (task body 폐기) 채택. 근거 = D-04 (스펙 우선) / D-19 (별칭 회피) 정신
   - `docs/superpowers/plans/DECISIONS.md` 에 D-NN entry 추가 (충돌 list + 결정 + 실행 plan + 영향) → Tier 2 자율 진행
   - spec 본문 갱신 필요 (Tier 3) 면 즉시 block 처리
   - 일치하면 entry 미작성, 그대로 4번으로
4. **TDD** — failing acceptance test 작성 → 구현 → 통과 (test 명은 G-0 채택 결정의 SSOT schema 기준)
5. **DoD 5 게이트** — task 의 Acceptance test + G-0~4 직접 실행 (G-0 spec-sync 결정 반영 / G-1 test / G-2 / G-3 ruff+mypy --strict / G-4 task body 명시 metric. uv run pytest, ruff, mypy --strict / pnpm test, lint, typecheck)
6. **commit** (worktree branch 안에서) — `feat(<task>): <한 줄>`. Co-Authored-By/이모지/Generated with Claude Code 절대 금지
7. **task 파일 rename** — worktree 안에서 `git mv <claim> <done>` + commit `chore(<task>): done`
8. **다음 task 결정**:
   - `bash <main-repo>/scripts/next-task.sh` 호출 (cwd = worktree 라도 main repo 의 todo 상태 조회). exit 0 + task 출력 = 다음 있음 / exit 1 = 없음
   - 다음 있으면: `git mv <next>.todo.md <next>.claimed.<worker>.md` + commit + 1번으로 돌아감
   - 다음 없거나 worker 가 stop 결정 (5-8 task 처리 후, 또는 다른 module 진입 시 양보) → 9번으로
9. **chain 종료** — `bash <main-repo>/scripts/finish-task.sh <첫-task> <worker> done`. main rebase + ff merge + worktree 정리. main 에 multi-task commit 일괄 반영.

### chain stop 판단 (worker Tier 1 자율)

- 같은 module/feature 끝나면 stop (예: PII T1-01/02/03 끝나면 T1-04 같은 다른 module 은 다른 worker 양보)
- 5-8 task 처리 후 stop (컨텍스트 보호)
- next-task 가 다른 layer 의 task 라면 stop 권장 (다른 worker 가 잡도록)
- acceptance test fail 또는 spec 충돌 발생 → 그 task 만 `bash <main-repo>/scripts/finish-task.sh <task> <worker> block "<사유>"` 후 worker 자체는 chain 까지의 것은 `git push` 안 하고 worktree 유지 → 사용자 호출 대기

### Tier 자율 결정 분기 (INDEX.md 의 표 그대로)

- Tier 1 (spec 안에 닫힘) — 자율 실행, 기록 없음
- Tier 2 (spec 사이 정합 영향) — `docs/superpowers/plans/DECISIONS.md` 에 누적 entry 추가 (D-NN format) + 자율 진행
- Tier 3 (spec 본문 갱신 필요 또는 충돌) — `scripts/finish-task.sh <task> <worker> block "<사유>"` → 사용자 호출
- Tier 4 (마감/scope 영향) — 동일하게 block + 사유에 즉시 호출 표시

### Merge 충돌 (worker 자율 해결, M-4 의도)

`finish-task.sh` 가 main rebase 시 충돌 발생 시:
1. 충돌 파일 = ours/theirs 중 logical merge (양쪽 의도 모두 반영)
2. `git add <file> && git rebase --continue`
3. 다시 `scripts/finish-task.sh <task> <worker> done`
4. 못 풀면 → `block "rebase conflict in <file>: <사유>"`

### Worker 가 *하지 말 것*

- main repo (`/Users/kwcheon/upstage-hakathon`) 에서 직접 작업 — 항상 worktree 안에서만
- 다른 worker 의 worktree 또는 claim 파일 건드리기 — atomic rename queue 가 격리
- Co-Authored-By: Claude / Generated with Claude Code 푸터 — CLAUDE.md §1 글로벌 룰 준수
- 이모지 사용 — §5 글로벌 룰 준수
- spec 본문 직접 수정 — Tier 3 격이라 block 으로만

### Controller (=본 메인 세션) 가 할 일

- worker 띄우기: `scripts/spawn-worker.sh <suffix>` 후 사용자에게 진입 명령 안내
- 진행 모니터링: `ls docs/superpowers/plans/tasks/layer-N/` 의 done/blocked 비율
- Tier 3/4 blocked 응답: `.blocked.md` 본문 확인 후 spec 수정 또는 결정 후 todo 로 되돌리기
- Layer 종료: `scripts/verify-task.sh layer-N` + `scripts/advance-layer.sh N+1`
- 중간 메모리 갱신: 진행 상황 누적 시 `~/.claude/projects/.../memory/l*-execution-progress.md` 업데이트
