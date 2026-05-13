---
name: T-S4-tier2-live-cache-miss-fixture
layer: staging
spec_refs: [spec-2 §5, spec-13 §RiskList Tier 2, INDEX.md Phase 3]
depends_on: [T4-33-demo-polish, T-S1-prebake-real-upstage]
status: todo
sprint: demo-D-3
---

# T-S4 — Tier 2 라이브 cache miss 시연용 fixture 준비 (시연 D-3)

**Goal:** 시연 도중 운영자가 "라이브 cache miss" 시나리오를 안정적으로 시연할 수 있게
Tier 2 cache 를 비운 새 sample PDF 1건 (sample-4-live) 준비. SSE 9 stage 가 실시간
streaming 되는 모습 시연.

## Acceptance test

시연 도중 운영자가:
1. landing 의 upload zone 클릭 → sample-4-live.pdf 업로드
2. SSE 9 stage 가 frontend stage progress 에 1초 ~ 30초 사이로 순차 표시
3. done 시 ReportPage 정상 렌더링

## DoD

- [ ] sample-4-live.pdf 준비 (sample-1/2/3 와 다른 PDF)
- [ ] backend Tier 2 cache 비움 (또는 ttl 0 으로 첫 호출 보장)
- [ ] 시연 30 sec 전 ~30 sec 동안 backend 의 admin per_api_stats 가 호출 가산 표시 = 라이브 증명

## Implementation pointer

- sample-4-live.pdf = sample-2-warn 변형 (조항 1-2개 다른 새 PDF). 자기 자료 마스킹 + 회사명/근로자명 가공
- backend POST /api/v1/jobs (mode B) flow 가 자연스럽게 작동해야
- 시연 도중 backend 의 Upstage API 실패 시 → fallback: prebaked sample-2-warn 으로 navigate (failsafe)
- frontend 에 retry/fallback button 노출 여부 = 운영자 결정

## Block reason — staging

D-83 결정. controller-direct chain 자율 범위 밖. 시연 D-3 (2026-05-19) 매뉴얼 실행.
