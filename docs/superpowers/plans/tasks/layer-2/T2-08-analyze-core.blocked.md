---
name: T2-08-analyze-core
layer: 2
spec_refs: [spec-9 D-5, spec-8 D-1]
depends_on: [T2-01-report-response-models, T1-06-upstage-parse, T1-07-upstage-extract, T1-08-upstage-classify, T1-09-upstage-chat, T1-10-upstage-embed]
status: todo
---

# T2-08 — analyze_to_clean_report 순수 함수

**Goal:** `analysis/core.py` 에 `analyze_to_clean_report(file_path: Path) -> AnalysisResult` — 순수 함수 (DB 미접근, event 미발행). parse → extract → classify (contract type) → classify_dim (T2-09) → retrieve (T2-10) → compare (T2-11) → assemble (T2-12). carded clauses N=0 → `NoClausesError` raise. prebake CLI 와 코드 공유 가능.

## Files

- Create: `backend/src/app/analysis/__init__.py`, `backend/src/app/analysis/core.py`
- Create: `backend/src/app/analysis/errors.py` (`NoClausesError`)
- Create: `backend/src/app/analysis/types.py` (`AnalysisResult`)
- Create: `backend/tests/analysis/__init__.py`, `backend/tests/analysis/test_core.py`

## Acceptance test

```python
# tests/analysis/test_core.py
import pytest
from pathlib import Path
from app.analysis.core import analyze_to_clean_report
from app.analysis.errors import NoClausesError
from app.analysis.types import AnalysisResult

def test_analyze_returns_result_for_normal_pdf(monkeypatch, tmp_path):
    pdf = tmp_path / "ok.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    # 4종 Upstage 호출 모두 mock — sample fixture 사용
    _patch_upstage_pipeline_ok(monkeypatch)
    result = analyze_to_clean_report(pdf)
    assert isinstance(result, AnalysisResult)
    assert result.report.carded_clauses >= 1
    assert isinstance(result.parties, list)

def test_no_clauses_raises_no_clauses_error(monkeypatch, tmp_path):
    pdf = tmp_path / "blank.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    _patch_upstage_pipeline_empty(monkeypatch)  # extract 가 빈 조항
    with pytest.raises(NoClausesError):
        analyze_to_clean_report(pdf)

def test_analysis_result_parties_extracted(monkeypatch, tmp_path):
    pdf = tmp_path / "ok2.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    _patch_upstage_pipeline_ok(monkeypatch)
    result = analyze_to_clean_report(pdf)
    assert len(result.parties) >= 1  # 최소 1자 (사용자, 상대방)
```

## DoD

- [ ] G-1: 3 test 통과 (helper `_patch_upstage_pipeline_*` 는 conftest 에 정의)
- [ ] G-2: Upstage 4종은 `httpx.MockTransport` + 사전 녹화 fixture, Chroma 는 실파일 (T1-22~T1-24 시드)
- [ ] G-3: mypy strict + ruff clean. `AnalysisResult` = `dataclass(frozen=True)` `{ report: ReportResponse, parties: list[str] }`
- [ ] G-4: spec-9 D-5 의 carded N=0 → NoClausesError + spec-8 D-1 의 순수성 (DB 미접근, asyncio.Queue 미사용)

## Implementation pointer

- spec-9 D-5: `analyze_to_clean_report` 시그니처 + carded N=0 분기
- spec-8 D-1: 코어 = 순수 함수. event/DB 부수효과는 `_analyze_with_stage_events` (T2-13) 가 별도 래핑
- 호출 순서: Layer 1 parse → extract → contract type classify → T2-09 dimension classify → T2-10 retrieve → T2-11 compare → T2-12 assemble
- prebake CLI (T2-20) 가 동일 함수 호출 — 코드 공유 = 순수성 보장의 직접 이유
- `parties: list[str]` = extract 결과의 당사자 이름 — opt_in=true 시 restore_walker 입력 (PII leak 방어 = ReportResponse 안에 두지 않음)

## Block reason (worker=controller-direct, 2026-05-13T07:24:58Z)

spec-8 §2.2 SSOT 시그니처 (async, clients: UpstageClients, parties: dict[str,str]) 충돌 + T2-09~12 helper (_classify_dimensions, _run_retrieving, _run_comparing, assemble_report) 가 본 task 호출 site 의 의존. depends_on 순서 잘못 (T2-08 이 T2-09~12 후에 진입해야). Tier 3 block — T2-09~12 완료 후 T2-08 재진입 권장. 사용자 결정 대기.

## Block reason 추가 (controller-direct, 2026-05-13 Cluster B 마무리)

T2-09/10/11/12 done (D-39 cluster B 본문 채택). T2-08 재진입에 필요한 결정 4건:

1. **ParsedDocument → list[ExtractedClause] 변환** — `ParsedDocument.pages[*].paragraphs[]` 를 ExtractedClause (id/clause_text/clause_order/page) 로 펼치는 helper 없음. 위치 후보:
   - `services/clauses.py` (신규, services/ 컨벤션 정합)
   - `services/analyze.py` 내부 helper (T2-08 본문)
   D-39 정신은 spec 본문 SSOT 인데, spec-9 §8 의 `analyze_to_clean_report` 가 `extract_result.clauses` 가정 — 현재 Upstage extract 응답 `ExtractedFields` 는 flat fields 만 갖고 clauses 미보유. 변환 위치/시그니처 결정 필요.

2. **PII pre_mask_for_external 호출 단위** — spec-5 §5.4 가 (text -> masked, mapping) 단일 호출 형태. spec-9 §8 의 `pre_mask_for_external(raw_extract.clauses)` 는 list 입력 가정 (mapping 누적). 두 시그니처 중 어느 쪽 채택할지 결정 필요 (per-clause 호출 + mapping merge vs API 변경).

3. **AnalysisResult.parties 타입** — task body `list[str]` ↔ spec-9 §8 `dict[str, str]` (placeholder ↔ 실제값 매핑). D-39 정신은 spec 본문 → `dict[str, str]` 채택, task body 폐기. 명시 결정 필요.

4. **ContractType classify 호출 site** — spec-9 §8 는 contract_type 결정 후 `build_extract_schema(contract_type)` 로 IE 호출. `app.upstage.classify.classify(file_path)` 와 `app.upstage.schemas.build_extract_schema()` 둘 다 존재 — 호출 순서 = parse → classify → extract.

위 4건 + ParsedDocument 의 paragraph 구조 (content/text/bbox 등) 가 실제 Upstage Document Parse 응답 shape 와 매칭하는지 plan 단계 확인 필요. Tier 3 block 유지. 사용자 결정 후 재진입.
