# Tier 2 자율 결정 누적

worktree 자율 실행 도중 발생한 spec 사이 정합 영향 + 일반화 가능 결정의 단일 기록처. INDEX.md 의 Tier 분류 (1~4) 중 Tier 2 만 본 파일에 누적. Tier 3/4 는 `.blocked.md` body 에서 사용자 호출.

각 entry 형식:

```
## D-NN  <한 줄 요지>
- date: YYYY-MM-DD
- task: T<L>-<NN>-<slug> 또는 plan-step
- spec_refs: [spec-X §Y, ...]
- 결정: <본문>
- 영향: <후속 task / spec 갱신 필요 여부>
```

---

## D-01  sample 3건의 계약 종류 매핑 변경 (정규직 only → 정규직/단시간/외주)

- date: 2026-05-13
- task: plan-step-3 (사용자 자료 배치)
- spec_refs: [spec-15 §10.5, spec-15 §11]
- 결정: 사용자가 제공한 sample HTML 3건의 시나리오는 spec-15 §10.5 의 "정규직 정상/주의/위법" 가정과 다음과 같이 매핑된다.
  - sample-1-normal (스타트업 백엔드 정규직) → green/normal — 정규직, 가산수당 50%, 수습 95%, 4대보험·퇴직금 명시
  - sample-2-warn (카페 단시간 알바) → amber/warn — 단시간 1주 15시간, 수습 시급 70%(단시간 감액 위반 1건), 단시간 4대보험 회색지대
  - sample-3-violation (IT 외주 위장도급) → red/violation — 위약금 200만(§20), 포괄임금, 수습 50%, 4대보험 배제, 퇴직금 미지급, 광범위 경업금지
- 영향:
  - dimension 커버리지가 spec-15 §10.5 가정보다 풍부해짐 (정규직 + 단시간 + 외주위장 위장도급의 3 시나리오 = 10 dimension 중 임금/근로시간/수습/4대보험/퇴직금/위약금/경업금지/계약기간 8 dimension 까지 자연 발현)
  - spec-15 §10.5 본문 갱신 필요는 없음 (narrative 매트릭스의 정상/주의/위법 라벨은 그대로 유지, 계약 종류만 다양화)
  - Layer 1 의 T1-25 (sample HTML narrative 본문) 작성 시 본 매핑 그대로 채택
  - prebake (Layer 2) 의 sample 3건 입력 PDF 도 본 매핑 그대로 채택

## D-04  Upstage cap 환경변수 이름 = `_CAP` (T0-04) > `_CONCURRENCY` (spec-1 §8)

- date: 2026-05-13
- task: T0-04-settings
- spec_refs: [spec-1 §8, T0-04 acceptance]
- 결정: T0-04 의 acceptance test 가 `s.upstage_parse_cap == 1` 등 `_CAP` 변수명을 검증함. spec-1 §8 표는 `UPSTAGE_PARSE_CONCURRENCY` 등 `_CONCURRENCY` 명. 두 이름 충돌 시 task acceptance test 가 단일 진실. Settings field = `upstage_*_cap`, .env.example = `UPSTAGE_*_CAP`.
- 영향:
  - spec-1 §8 본문 갱신 필요 (Tier 3 격상 후보, 마감 후 처리)
  - spec-7 §4.2 의 cap 표기도 동일하게 `_CAP` 으로 통일
  - 후속 task 의 ratelimiter / asyncio.Semaphore 호출은 `settings.upstage_*_cap` 로 참조

## D-03  shellcheck 미설치 — bash 스크립트 정적 분석 skip

- date: 2026-05-13
- task: T0-18-scripts-helper
- spec_refs: [T0-18 G-3]
- 결정: 본 데모 환경에 `shellcheck` 미설치 (`brew install shellcheck` 미실행). T0-18 의 G-3 (`shellcheck scripts/*.sh` clean) 는 skip. 대신 `bash -n` (syntax check) + worktree smoke cycle 통과로 G-1 충족.
- 영향: 신규 bash script 추가 시 동일 수준 (bash -n + smoke) 으로만 검증. shellcheck warning 은 후속 보강 항목.

## D-02  LibreOffice 미설치 — HWP 입력 시연 보류

- date: 2026-05-13
- task: plan-step-3 (사용자 자료 배치)
- spec_refs: [spec-7 §HWP 변환, spec-1 §8 (LIBREOFFICE_PATH)]
- 결정: 본 데모 환경 (macOS) 에 LibreOffice 미설치. `.env` 의 `LIBREOFFICE_PATH` 는 spec-1 §8 의 placeholder 경로 그대로 두되, HWP/HWPX 입력 의존 task (Layer 1 변환 어댑터) 는 `.blocked.md` 처리 후 추후 결정. 본 데모 sample 3건은 모두 HTML→PDF 변환된 PDF 라 LibreOffice 무관.
- 영향:
  - HWP/HWPX 변환 어댑터 task 는 acceptance test 에서 LibreOffice 의존 부분만 skip 또는 `.blocked.md` 처리
  - 데모 시연에서 HWP 업로드 시나리오 제외, PDF 3건만 사용
  - spec-7 본문 갱신은 마감 후 별도 처리 (Tier 3 격상 가능성)
