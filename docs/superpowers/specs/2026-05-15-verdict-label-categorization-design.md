# Verdict 라벨 카테고리 분리 설계

분석 페이지 리디자인 후속. comparing 단계 완료 셀의 라벨이 verifier 의 모든 비-pass 판정을 "검토 실패" 로 일괄 표기해 사용자에게 의미 없는 부정 신호를 노출하던 문제를 정리한다.

## 1. 배경

`frontend/src/features/analyze/comparingView.ts:doneCellVerdictLabel` 는 verifier 의 `verdict !== "pass"` 를 무조건 "검토 실패" 빨간 배지로 분류한다. 그러나 SSE 캡처(`/tmp/sse3.log`)에서 관찰된 verifier `verdict="fail"` 케이스는 모두 다음과 같은 출처 가드다.

- `["판례 인용 부재"]`
- `["판례 인용 번호(sec_001) 미등록", "표준 인용 문구 미포함"]`
- `["판례 인용이 fixture에 존재하지 않음", "표준 인용이 standards_top3에 포함되지 않음"]`

verifier 가드는 시스템 품질 제어용이며, 잡힌 셀이 가리키는 "사용자가 취할 수 있는 액션" 이 없다. 반면 backend 의 `orchestrator.py` 는 별도로 `CellFailedError("analyzer_fail")` 경로(agent A/B 가 예외로 종료)로 운영성 외부 오류를 잡는다. 라벨은 이 둘을 구분해야 한다.

## 2. 의사 결정

- D-1. done 셀 라벨은 단일화한다 — "검토 완료". `rewrite_attempts` 기반 "재작성 N회 → 통과" 도 흡수. 라벨이 다단계로 갈리면 사용자에게 추가 정보 가치가 없다.
- D-2. "검토 실패" 라벨은 외부 오류(agent 단위 실패) 한 종류에만 부여한다. 톤은 회색 — 사용자 책임 아님을 시각적으로 분리.
- D-3. verifier `verdict !== "pass"` 자체는 라벨 분기에서 제외한다. 사용자 액션 불가하므로 일반 done 셀과 동일하게 "검토 완료" 로 흡수.
- D-4. 분기 시그널은 `agents.{a|b|judge|verifier}.status === "failed"` 한 가지로 충분. backend 가 이미 `agent_done.status: "ok" | "failed"` 를 모든 agent 종결 경로에서 발행 중이고, frontend `applyAgentDone` 가 슬라이스에 보존하고 있다.
- D-5. backend / 다른 frontend 모듈 변경 없음. `comparingView.ts` + `ComparingDetail.tsx` + 두 테스트 파일만 손댄다.

## 3. 분류 모델

done 셀(`cell.status === "done"`) 안에서 두 카테고리.

| outcome | 시그널 | 라벨 | 톤 |
|---|---|---|---|
| `completed` | 모든 `agents[*].status` 가 `failed` 가 아님 | "검토 완료" | 기존 초록 (`text-risk-green` / `bg-riskBg-green` / `border-emerald-100`) |
| `failed` | `agents.{a,b,judge,verifier}` 중 하나라도 `status === "failed"` | "검토 실패" | 회색 (`text-ink-500` / `bg-ink-100` / `border border-ink-300/40`) |

## 4. 함수 재설계 (comparingView.ts)

기존 `doneCellVerdictLabel(cell: CellSlice): string` 단일 함수를 outcome 분기와 표시 라벨로 분리한다.

```ts
export type DoneCellOutcome = "completed" | "failed";

export function doneCellOutcome(cell: CellSlice): DoneCellOutcome {
  const anyFailed = AGENT_ORDER.some((id) => cell.agents[id].status === "failed");
  return anyFailed ? "failed" : "completed";
}

export function doneCellLabel(outcome: DoneCellOutcome): string {
  return outcome === "failed" ? "검토 실패" : "검토 완료";
}
```

outcome 을 별도 값으로 노출하는 이유는 두 가지다. (1) 테스트가 의미 단위로 단언 가능. (2) 소비자(`ComparingDetail`)가 표시 문자열 비교(`label === "검토 실패"`) 같은 부서지기 쉬운 의존을 갖지 않게 된다.

## 5. ComparingDetail.tsx DoneRow

분기 시그널을 outcome 로 옮기고 배지 클래스만 두 개로 가른다.

```tsx
const COMPLETED_BADGE =
  "al-badgepop text-[9.5px] font-bold text-risk-green bg-riskBg-green border border-emerald-100 rounded-sm px-2 py-0.5";

const FAILED_BADGE =
  "al-badgepop text-[9.5px] font-bold text-ink-500 bg-ink-100 border border-ink-300/40 rounded-sm px-2 py-0.5";

function DoneRow({ cell }: { cell: CellSlice }) {
  const outcome = doneCellOutcome(cell);
  const label = doneCellLabel(outcome);
  return (
    <div className="flex items-center justify-between text-[11.5px] py-1.5 border-b border-ink-200/60 text-ink-700">
      <span>{cell.title}</span>
      <span className={outcome === "failed" ? FAILED_BADGE : COMPLETED_BADGE}>{label}</span>
    </div>
  );
}
```

## 6. 테스트

`frontend/src/features/analyze/__tests__/comparingView.test.ts`
- 기존 "통과" / "재작성 1회 → 통과" / "검토 실패" 케이스 제거
- `doneCellOutcome`
  - agents 가 모두 ok 이고 verify turn 이 없으면 `"completed"`
  - agents 가 모두 ok 이고 마지막 verify verdict 가 `"fail"` 이어도 `"completed"` (verifier 가드 셀이 검토 완료로 흡수되는지 명시 단언)
  - `agents.a.status === "failed"` 면 `"failed"`
  - `agents.verifier.status === "failed"` 면 `"failed"`
- `doneCellLabel` — `"completed"` → `"검토 완료"`, `"failed"` → `"검토 실패"`

`frontend/src/features/analyze/__tests__/ComparingDetail.test.tsx`
- 기존 "검토 실패 완료 조항은 '검토 실패' 빨강 배지" 테스트를 갱신: analyzer_fail 픽스처(`agents.a.status="failed"`)로 회색 배지 단언
- 신규: verdict=fail 이지만 agents 가 다 ok 인 픽스처가 "검토 완료" 초록 배지로 노출되는지 단언

## 7. 영향 없는 부분

- backend (event schema, orchestrator, agent 들): 변경 0
- `agentState.ts`, `sseMapper.ts`, `state.ts`: 변경 0 — 시그널은 이미 들어와 있음
- `splitCells`, `ClauseTrace`, inflight/queued 섹션: 변경 0
- 최종 리포트(`/reports/<id>`) 카드: 별개 코드 경로. 본 설계 범위 밖

## 8. 위험과 처리

- 셀이 inflight 도중 agent failed 가 발행되는 경우: `splitCells` 의 `isInflight` 가 `status !== "pending"` 으로 판정해 failed 도 inflight 그룹에 남는다. 사용자는 inflight 에서 진행을 보다가 cell_done 도착 시 done 그룹의 "검토 실패" 행으로 자연 전이. 추가 처리 불필요
- 모든 agent 가 시작 안 한 채 cell_done 이 도착하는 이론적 케이스: 현재 backend 흐름상 발생하지 않지만, 발생해도 outcome 은 `"completed"` 로 떨어진다 — failed 시그널 없음에 부합

## 9. DoD

- `pnpm test` 그린 (comparingView + ComparingDetail 갱신 테스트 포함)
- `pnpm lint`, `pnpm typecheck` 그린
- 기존 라벨 "통과", "재작성 N회 → 통과" 가 코드/테스트에서 사라짐
- 빨간 톤 "검토 실패" 배지가 사라지고 회색 톤만 남음
