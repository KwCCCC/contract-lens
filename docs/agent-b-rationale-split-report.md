# Agent B rationale 분리 회귀

**작업 일시**: 2026-05-15
**spec**: docs/superpowers/specs/2026-05-15-agent-b-rationale-split-design.md
**plan**: docs/superpowers/plans/2026-05-15-agent-b-rationale-split.md

## 1. 변경 요약

### Schema
- `AnalyzerBOut.rationale` 제거 → `stat_rationale` + `precedent_rationale` (모두 필수)
- `extra="forbid"` 유지 (legacy `rationale` 호출 → ValidationError)

### Prompt
- `SYSTEM_PROMPT_B` markdown 형식 (`textwrap.dedent`)
  - `# Agent B 시스템 프롬프트` / `## 절대 금지` / `## 출력 분리` / `### stat_rationale` / `### precedent_rationale` / `## 자기 검증`
  - cross-pollution 금지 룰 (stat 에 case_no 금지 / precedent 에 % N= 금지)
  - 자기 검증 룰 (submit 전 토큰 점검, 60% 의미 중복 점검)

### Phases
- `ANALYZER_B_PHASES.compose`: 두 rationale 독립 초안 manual
- `ANALYZER_B_PHASES.conclude`: 두 rationale 인자 명세 + 자기 검증 참조
- `JUDGE_PHASES.review_b`: 두 rationale 필드 명세 + cross-pollution rewrite 권고

### Adapter
- `legacy_adapter.to_legacy_output`:
  - stat.reason ← b_out.stat_rationale
  - precedent.reason ← f"{cited_str} - {b_out.precedent_rationale}" 또는 b_out.precedent_rationale
  - stat.relevant ← b_out.sample_size > 0 (이전 True 고정)

### 기존 테스트 회귀
- `test_schemas.py`, `test_agent_b.py`, `test_agent_b_chroma.py`, `test_agent_judge.py`, `test_legacy_adapter.py`, `test_orchestrator.py`, `test_multiagent_pdf_flow.py` — `AnalyzerBOut(rationale=...)` 픽스처 모두 두 필드로 갱신

## 2. 단위 테스트

| 영역 | 결과 |
|---|---|
| test_analyzer_b_schema (신규 4) | PASS |
| test_agent_b_system_prompt (확장 6) | PASS |
| test_analyzer_b_phases (신규 4) | PASS |
| test_judge_phases_review_b (신규 2) | PASS |
| test_legacy_adapter_split (신규 5) | PASS |
| multiagent 전체 + pipeline + assemble + multiagent_pdf_flow 회귀 (146) | PASS |

## 3. 시연 회귀 (4 sample PDF)

본 보고서 작성 시점에는 사용자가 PDF 분석 수행 대기. 분석 완료 후 다음 점검 결과를 채움:

```bash
# 캐시 비움 후 PDF 업로드 → 분석 완료 → report id 확보
REPORT_ID=$(sqlite3 data/contract.db "SELECT id FROM reports ORDER BY created_at DESC LIMIT 1;")

# 1. stat.reason ≠ precedent.reason 확인
# 2. stat 박스에 case_no 토큰 없는지
# 3. precedent 박스에 % / N= 토큰 없는지
```

- stat.reason ≠ precedent.reason: 분석 후 채움
- stat 박스 case_no 토큰 0건: 분석 후 채움
- precedent 박스 % / N= 토큰 0건: 분석 후 채움

## 4. 한계

- LLM 의 cross-pollution 자기 검증 룰 신뢰도 — 시연 1회 결과 보고 prompt 추가 조정 가능 (R1)
- stat_rationale='통계 자료 부족' fallback — _assemble_stat 의 distribution 합성 path 정상 (R2)
- 옛 prebake/cached report 호환성 — 본 작업 시작 시 캐시 비우기로 대응 (R3)
- 본 plan 범위 밖 fail (seed_data_case / seed_data_stat 6건) — 이전 plan 의 mock 합성 관련, 별개 후속 plan
