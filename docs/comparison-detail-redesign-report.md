# 비교 자료 detail 재설계 회귀

**작업 일시**: 2026-05-15
**spec**: docs/superpowers/specs/2026-05-15-comparison-detail-redesign-design.md
**plan**: docs/superpowers/plans/2026-05-15-comparison-detail-redesign.md

## 1. 변경 요약

### backend
- DIM_DISTRIBUTION_RULES 10 dim 매핑 (`backend/src/app/domain/dim_distribution.py`)
- StatCell.distribution / meta_note / PrecedentCell.similar_cases (Pydantic Optional)
- `_assemble_stat`: severity-bucket 매칭 + is_user_position=True
- `_assemble_precedent`: extra_hits 의 case_no -> similar_cases
- openapi.json 재생성

### frontend
- openapi.ts 재생성 (DistributionPoint 타입 자동 박힘)
- ComparisonRow demo 박스 디자인 — kind 기반 emerald/amber/red
- DistributionBar / SimilarCasesList 신규
- MyQuoteBlock 단순화 (italic blockquote + clause label + 외곽 박스 제거)
- sample4BMock.ts 갱신 (7 clause x distribution/meta_note/similar_cases)

## 2. 단위 테스트

| 영역 | 테스트 수 | 결과 |
|---|---|---|
| backend dim_distribution | 6 | PASS |
| backend report_schemas_distribution | 6 | PASS |
| backend assemble_stat_distribution | 5 | PASS |
| backend assemble_precedent_similar | 4 | PASS |
| backend assemble 회귀 | 16 | PASS |
| backend pipeline 회귀 | 23 | PASS |
| frontend ComparisonRow | 12 | PASS |
| frontend DistributionBar | 4 | PASS |
| frontend SimilarCasesList | 2 | PASS |
| frontend ComparisonGrid | 7 | PASS |
| frontend 전체 | 396 | PASS |

backend 합계: 60 / 60 PASS
frontend 합계: 396 / 396 PASS (61 파일)

## 3. typecheck

`pnpm typecheck` (tsc --noEmit) — 오류 없음.

## 4. 시각 회귀

환경 미가용 — dev server (http://localhost:5173) 미가동 상태. 시각 점검 미실행.

실 분석 코드 path 상태:
- backend `_assemble_stat` 가 dim_distribution_rules 활용해 distribution 합성
- frontend 가 StatCell.distribution 을 받아 DistributionBar 렌더
- backend `_assemble_precedent` 가 extra_hits case_no -> similar_cases 변환
- frontend 가 PrecedentCell.similar_cases 를 받아 SimilarCasesList 렌더
- API key 부재로 실 분석 미실행 — 후속으로 Upstage API key 환경에서 실 분석 회귀 권장

## 5. 한계 및 후속

### 5.1 distribution 출처
- 시연 수치는 정해진 합성치 (실 통계 아님). meta_note 에 출처 표기
- 정확한 실 통계로 교체 시 dim_distribution.py 수치 갱신만 필요 (코드 path 변경 불필요)

### 5.2 similar_cases retrieval 통합
- 현 `_assemble_comparisons` 가 RetrievedHits.precedent_extras 를 getattr fallback 으로 조회
- 실 retrieval 결과에 precedent_extras 가 채워지려면 retrieval 레이어 변경 필요 (별도 plan)
- 시연 mock 에는 직접 박혀있어 정상 동작

### 5.3 시각 회귀 자동화
- 현재 단위 테스트는 컴포넌트 동작 검증. 시각 회귀 (스크린샷 diff) 는 별도 — 후속 권장
