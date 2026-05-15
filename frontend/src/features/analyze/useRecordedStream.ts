import { useEffect } from "react";
import type { Dispatch } from "react";

import type { SseRecordingEvent } from "@/api/queries";
import type { SseSchema } from "@/api/events";

import { mapSseEventToAction } from "./sseMapper";
import type { AnalyzeEvent, AnalyzeState } from "./state";

// comparing stage 이후 events 의 wall-clock 만 가속
const COMPARING_REPLAY_SPEED = 2;

export function useRecordedStream(
  state: AnalyzeState,
  dispatch: Dispatch<AnalyzeEvent>,
): void {
  const recording = state.status === "recorded_replay" ? state.recording : null;
  // recording 객체 동일성 대신 내용 기반 키로 effect 재실행 방지
  const recordingKey = recording
    ? `${recording.captured_at}:${recording.duration_ms}`
    : null;

  useEffect(() => {
    if (recording === null) return;

    const events: SseRecordingEvent[] = recording.events;
    const comparingTs = (() => {
      for (const ev of events) {
        if (ev.type === "stage" && (ev.payload as { stage?: string }).stage === "comparing") {
          return ev.ts_ms;
        }
      }
      return null;
    })();

    const timers = events.map((ev) =>
      setTimeout(() => {
        // SseRecordingEvent.payload 는 type 필드를 제외한 wire event body
        const wireEvent = { type: ev.type, ...ev.payload } as SseSchema;
        const action = mapSseEventToAction(wireEvent);
        if (action === null) return;
        if (Array.isArray(action)) {
          for (const a of action) dispatch(a);
        } else {
          dispatch(action);
        }
      }, comparingTs !== null && ev.ts_ms >= comparingTs
        ? comparingTs + (ev.ts_ms - comparingTs) / COMPARING_REPLAY_SPEED
        : ev.ts_ms),
    );

    return () => {
      for (const t of timers) clearTimeout(t);
    };
    // recordingKey 변경 시에만 재실행 (recording 참조 변경 무시)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [recordingKey]);
}
