# Sample card 클릭 → 실 분석 SSE replay design

## 목적

랜딩 페이지의 `SampleCard` 클릭 시, 곧장 `/report/...` 로 점프하는 대신 분석 페이지의 실 SSE 흐름을 그대로 재생한다. 시연자가 실제 분석 UI/UX (cell × agent timeline, duration 표시, verdict 등) 를 보여줄 수 있게 한다.

## 비목적

- 시연용 PDF 다운로드 기능. 별도 동선 추가 없음.
- 백엔드 cache-hit 분기 변경. `lookup_cache` 흐름은 그대로.
- fake/시뮬레이션 progress UI 의 개선. 기존 `useTierOneFakeStream` 은 sample 경로에서 사용 중단 (다른 진입점이 있다면 그 경로는 유지).
- 재생 속도 가속/슬라이더 UI. 1x 고정.

## 현재 상태

| 자산 | 위치 | 비고 |
|------|------|------|
| Tier-1 fake stream hook | `frontend/src/features/analyze/useTierOneFakeStream.ts` | stage 단위 progress 시뮬레이션. cell·agent 이벤트 미발행 |
| SSE event reducer | `frontend/src/features/analyze/state.ts` | streaming/cancel_requested 에서 CELL_*, AGENT_* 처리. tier1_fake 에선 TIER1_FAKE_TICK 만 처리 |
| SSE mapper | `frontend/src/features/analyze/sseMapper.ts` | wire event → AnalyzeEvent dispatch |
| Sample 카드 | `frontend/src/features/landing/SampleCard.tsx:86-90` | 클릭 → `/report/${prebaked_report_id}` 직행 |
| Sample 메타 API | `backend/src/app/api/endpoints/samples.py` + `app/api/schemas/sample.py` | 현재 SampleMeta = id/title/industry/description/prebaked_report_id/risk_summary |
| prebake CLI | `backend/src/app/prebake/sample_cli.py` | `--mock` (기본) / `--no-mock` 으로 실 Upstage 호출. 결과를 `seed/prebaked_reports.json` 으로 커밋 |
| SSE 발행 | `app.sse.publisher.SsePublisher` (pipeline 안에서 사용) | wire event 발행 인터페이스 |

## 설계

### 데이터 모델

#### 새 fixture: `backend/seed/prebaked_sse/<sample_id>.json`

```json
{
  "sample_id": "sample-4-B",
  "captured_at": "2026-05-16T12:34:56Z",
  "duration_ms": 78421,
  "events": [
    { "ts_ms": 0,     "type": "stage",         "payload": { "stage": "queued", "stage_label": "분석 요청 접수" } },
    { "ts_ms": 245,   "type": "stage",         "payload": { "stage": "parsing", ... } },
    { "ts_ms": 4123,  "type": "cell_started",  "payload": { "cell_id": "c-001", "cell_index": 0, ... } },
    { "ts_ms": 4180,  "type": "agent_started", "payload": { "cell_id": "c-001", "agent_id": "baseline", ... } },
    ...
    { "ts_ms": 78400, "type": "done_persisted","payload": { "report_id": "<prebaked_report_id>" } }
  ]
}
```

- `ts_ms` = capture 시작 시점 0 기준 wall-clock offset
- `type` + `payload` = SSE wire event 와 1:1 (sseMapper 가 그대로 소화 가능한 형태)
- `done_persisted` 이벤트의 report_id 는 prebaked report 의 id 와 일치

별도 파일로 분리하는 이유: `prebaked_reports.json` 은 final report 컨테이너 (조항·verdict). SSE 녹화는 직교 차원이며 페이로드 부피가 크다.

#### Sample 응답 inline 노출

`SampleMeta` 에 `sse_recording` 필드 추가. 단, **두 endpoint 의 응답 형태를 분리한다**:

| Endpoint | sse_recording |
|----------|--------------|
| `GET /api/v1/samples` (list) | **포함 안 함** (lightweight, 랜딩 첫 로드 비용 보호) |
| `GET /api/v1/samples/{id}` (single) | **inline 포함** |

list 응답 스키마는 그대로 두고, single 응답에만 `sse_recording: SseRecording | None` 을 추가한다. 별도 endpoint (`/sse-recording`) 를 만들지 않는다.

`SseRecording` 스키마:

```py
class SseRecordingEvent(BaseModel):
    ts_ms: int
    type: str
    payload: dict[str, Any]

class SseRecording(BaseModel):
    captured_at: datetime
    duration_ms: int
    events: list[SseRecordingEvent]
```

### Capture 파이프라인 (백엔드)

#### 새 모듈: `backend/src/app/prebake/sse_capture.py`

- `RecordingPublisher(SsePublisher)`: 기존 publisher 를 wrapping. publish 호출 시 `(monotonic_ms_from_start, type, payload)` 를 in-memory list 에 append 하고 원본 publisher 로도 전달 (또는 dry mode 에선 원본 호출 생략).
- `dump_recording(sample_id, recording, out_dir)`: list 를 위 JSON 스키마로 직렬화하여 `seed/prebaked_sse/<sample_id>.json` 으로 저장.

#### `sample_cli` 통합

`sample_cli --no-mock` 실행 경로에 다음을 추가:

1. pipeline 시작 직전 capturing publisher 주입
2. pipeline 완료 후 dump_recording 호출
3. `--rerun-only` 처리와 동일하게, 기존 녹화가 있으면 skip 옵션 제공

`--mock` 경로는 timing 이 가짜이므로 녹화 대상 아님. mock 으로 prebake 한 sample 은 `sse_recording = None` 으로 응답.

#### Sample 모델·로딩

- `Sample` 모델에 `sse_recording_path: str | None` 컬럼 추가 (예: `seed/prebaked_sse/<id>.json`). 없으면 NULL.
- `load_prebaked` 가 `seed/prebaked_sse/` 디렉토리를 스캔하여 해당 sample 의 path 를 채운다.
- single sample endpoint 가 path 를 읽어 inline 직렬화.

대안: DB 에 JSON 자체를 저장. 부피가 커서 row read 비용이 우려되므로 path 만 저장하고 file system 에서 읽는 방식 채택.

### Replay 파이프라인 (프론트엔드)

#### 새 hook: `frontend/src/features/analyze/useRecordedStream.ts`

```ts
export function useRecordedStream(
  state: AnalyzeState,
  dispatch: Dispatch<AnalyzeEvent>,
  recording: SseRecording | null,
): void;
```

- `state.status === "recorded_replay"` 일 때만 활성
- `recording.events` 를 시간 순서 그대로 `setTimeout` 으로 dispatch
  - 각 wire event 를 `sseMapper.mapSseEventToAction` 으로 변환하여 그대로 reducer 에 넘김 → streaming 경로와 100% 동일한 state 변화
- unmount/state change 시 모든 timeout cancel
- 1x 고정. 가속 옵션 없음.

#### 새 상태: `recorded_replay`

`AnalyzeState` 에 추가:

```ts
| {
    status: "recorded_replay";
    sampleId: string;
    reportId: string;
    fileName: string;
    recording: SseRecording;
    // streaming 상태와 동일한 필드들 (cells, active_cell_index, prep_*, stage 등)
    stage: JobStage;
    stageLabel: string;
    progress: ProgressItem[];
    itemsDone: number | null;
    itemsTotal: number | null;
    isCatchUpPending: false;
    cells: CellSlice[];
    active_cell_index: number | null;
    prep_started_at: number;
    prep_ended_at: number | null;
    prep_duration_ms: number | null;
  }
```

reducer 의 `recorded_replay` 케이스는 `streaming` 케이스의 SSE event 처리 로직과 동일 (CELL_*, AGENT_*, SSE_STAGE, SSE_PROGRESS 모두 같은 핸들러 재사용). `SSE_DONE_PERSISTED` 도착 시 `tier1_redirect` 로 전이 (기존 sample 흐름과 동일하게 `/report/${reportId}` 로 리디렉트, opt-in 단계 건너뜀).

ergonomics 를 위해 streaming 케이스의 이벤트 핸들러를 별도 함수로 추출하고 두 케이스가 호출하는 형태로 리팩토링.

#### Tier-1 fake stream 제거 여부

기존 `useTierOneFakeStream` 은 sample 흐름 외 다른 진입점이 없으면 함께 삭제. 호출처가 다른 곳에 있으면 그대로 두고 sample 경로에서만 분기.

→ 코드 검색으로 확인 후 plan 단계에서 확정. 본 design 에서는 "sample 경로에서는 사용 중단" 만 명시.

#### `SampleCard` 변경

```ts
onClick: async () => {
  if (!sample.prebaked_report_id) return;
  // 1. report + single sample 둘 다 prefetch
  await Promise.all([
    queryClient.prefetchQuery({ queryKey: ['report', sample.prebaked_report_id], ... }),
    queryClient.prefetchQuery({ queryKey: ['sample', sample.id], queryFn: () => api.GET('/api/v1/samples/{sample_id}', { params: { path: { sample_id: sample.id } } }) }),
  ]);
  navigate(`/analyze/sample-${sample.id}`, {
    state: { recordedReplay: true, sampleId: sample.id, reportId: sample.prebaked_report_id, fileName: sample.title },
  });
}
```

prefetch 동안 버튼 disabled 상태 (시각적 변화 최소, ~수백 ms).

`sse_recording` 이 없는 sample (mock 으로 prebake 된 sample) 의 경우 onClick 은 기존 동작 (`navigate(/report/...)`) 으로 fallback.

#### `useAnalyze.deriveInitialState` 변경

```ts
if (navState?.recordedReplay && cachedSample?.sse_recording && cachedReport) {
  return {
    status: "recorded_replay",
    sampleId: navState.sampleId,
    reportId: navState.reportId,
    fileName: navState.fileName,
    recording: cachedSample.sse_recording,
    // streaming 초기값
    stage: "queued",
    stageLabel: "분석 요청 접수",
    progress: [],
    itemsDone: null,
    itemsTotal: null,
    isCatchUpPending: false,
    cells: [],
    active_cell_index: null,
    prep_started_at: Date.now(),
    prep_ended_at: null,
    prep_duration_ms: null,
  };
}
```

기존 tier1 분기는 다른 진입점이 남아있으면 유지, 없으면 제거.

### 시연 동선

1. 시연자: 랜딩에서 SampleCard 클릭
2. (prefetch ~수백 ms, 시각적 변화 최소)
3. `/analyze/sample-<id>` 진입 → 즉시 stage label "분석 요청 접수" + 실 분석과 동일한 UI
4. recording.duration_ms (sample 별 60-120s 추정) 동안 cell × agent timeline 진행. 각 agent duration (+8.0s 등) 은 녹화된 값 그대로 표시
5. `done_persisted` 시점에 `tier1_redirect` 로 전이 → `/report/${reportId}` 로 자동 이동
6. report 페이지는 prefetch 되어 있어 즉시 렌더

## 단위 분해 및 경계

| 단위 | 책임 | 의존성 |
|------|------|--------|
| `RecordingPublisher` (백엔드) | SSE 이벤트를 `(ts_ms, type, payload)` 로 캡처 | `SsePublisher` 인터페이스 |
| `dump_recording` (백엔드) | 캡처 리스트를 JSON 으로 직렬화 + 디스크 쓰기 | 파일시스템 |
| `sample_cli --no-mock` (수정) | capturing publisher 주입 + dump 호출 | 위 두 단위 |
| `Sample.sse_recording_path` (백엔드 모델) | 녹화 fixture 경로 저장 | DB |
| `load_prebaked` (수정) | `seed/prebaked_sse/` 스캔 후 path upsert | 파일시스템, DB |
| `GET /api/v1/samples/{id}` 응답 확장 | path 읽어 SseRecording inline 직렬화 | DB, 파일시스템 |
| `useRecordedStream` (프론트) | recording.events 를 timing 그대로 dispatch | sseMapper, reducer |
| Reducer `recorded_replay` 케이스 | streaming 과 동일한 SSE event 처리 | streaming 핸들러 추출 |
| `SampleCard` (수정) | prefetch + navigate with navState | react-query, react-router |
| `useAnalyze.deriveInitialState` (수정) | navState 가드로 recorded_replay 초기 상태 도출 | react-query cache |

각 단위는 단일 책임이며 인터페이스는 위 표의 입력/출력으로 닫힘. capturing publisher 는 기존 publisher 인터페이스를 그대로 구현하여 pipeline 코드 수정 없이 plug-in 가능.

## 데이터 흐름

```
[prebake 단계, 1회]
sample_cli --no-mock
  → run_pipeline(capturing publisher)
  → events captured (ts_ms, type, payload)
  → dump_recording → seed/prebaked_sse/<id>.json (git commit)

[배포 startup]
load_prebaked
  → seed/prebaked_sse/*.json 스캔
  → Sample.sse_recording_path 채움

[런타임]
랜딩 SampleCard 클릭
  → prefetch GET /api/v1/samples/{id}  (응답에 sse_recording inline)
  → prefetch GET /api/v1/reports/{report_id}
  → navigate(/analyze/sample-<id>, { state: { recordedReplay: ... } })

AnalyzePage 마운트
  → deriveInitialState → status: "recorded_replay"
  → useRecordedStream 활성
    → setTimeout 으로 events 시간 순 dispatch
    → 각 dispatch 마다 sseMapper → reducer → state.cells / state.stage 업데이트
  → recording 끝 → SSE_DONE_PERSISTED → tier1_redirect → /report/<id>
```

## 에러 처리

| 상황 | 처리 |
|------|------|
| `sse_recording = None` (mock 으로 prebake 된 sample) | SampleCard 가 기존 동작 (`/report/<id>` 직행) 으로 fallback |
| prefetch 중 네트워크 실패 | SampleCard onClick 이 error toast 후 동작 안 함 (현재 패턴 따름) |
| recording 파일 누락 / 디스크 read 실패 | API 가 `sse_recording = None` 반환. 위와 같이 fallback |
| 페이지 unmount 도중 timeout | useEffect cleanup 에서 모든 timeout cancel |
| `done_persisted` 이벤트 누락된 녹화 (incomplete capture) | 마지막 event dispatch 후 reducer 가 `streaming` 상태에 머무름. 운영 차원에서 capture 검증 필수. plan 에 capture 시 sanity check 추가 |

## 테스트

| 레벨 | 대상 |
|------|------|
| 백엔드 단위 | `RecordingPublisher` 의 ts_ms 단조 증가, 모든 publish 호출 캡처 |
| 백엔드 단위 | `dump_recording` JSON schema 검증 |
| 백엔드 단위 | `GET /api/v1/samples/{id}` 응답에 sse_recording inline 포함 (path 있을 때) / None (없을 때) |
| 백엔드 단위 | `GET /api/v1/samples` list 응답에 sse_recording 비포함 |
| 프론트 단위 | `useRecordedStream` 가 events 를 ts_ms 순서대로 dispatch. cleanup 시 cancel |
| 프론트 단위 | Reducer `recorded_replay` 케이스가 streaming 과 동일하게 CELL_*, AGENT_* 처리 |
| 프론트 단위 | `SampleCard` 클릭 시 sse_recording 있으면 navigate(/analyze/...) + state 전달. 없으면 navigate(/report/...) fallback |
| E2E | (선택) landing-mode-*.spec 에 sample card 클릭 → analyze 페이지 진입 검증 1건 |

## 시연 D-3 (2026-05-19) 일정 가이드

- T-A. 백엔드 capture 인프라 + `sample_cli` 통합 + load_prebaked 확장
- T-B. `/samples/{id}` 응답 확장
- T-C. 실제 3 sample 녹화 (`sample_cli --no-mock` 실행, Upstage 비용 발생)
- T-D. 프론트 reducer `recorded_replay` 케이스 + `useRecordedStream`
- T-E. `SampleCard` + `useAnalyze.deriveInitialState` 변경
- T-F. 테스트 + E2E

T-C 는 Upstage 호출 quota 와 prebake 안정성에 의존. T-A/B/D/E/F 와 병렬 진행 가능.
