---
name: T-S1-prebake-real-upstage
layer: staging
spec_refs: [spec-15 §3.6, §10.5.2, spec-1 §9, spec-5 P-1~P-5]
depends_on: [T2-20-prebake-sample-iterative]
status: done
sprint: demo-D-3
---

# T-S1 — sample 3건 실 Upstage 호출 + reports 적재 (시연 D-3 staging)

**Goal:** D-82 결정에 따라 실 Upstage 4 API (Parse/Extract/Classify/Solar) 로 sample
PDF 3건 1회 분석 → reports row INSERT (id=samples.prebaked_report_id) + narrative
diff PASS 확인. 시연 D-3 (2026-05-19) 매뉴얼 실행 task.

## Acceptance test

```bash
cd backend
# .env 의 UPSTAGE_API_KEY 활성화 확인
uv run python -m app.prebake.sample_cli --no-mock
echo $?  # 0
sqlite3 ../data/contract.db "SELECT COUNT(*) FROM reports WHERE id LIKE 'rpt_sample-%';"
# 3
```

## DoD

- [x] sample 3건 실 호출 1 cycle 완료 (3 sample × 4 API)
- [-] narrative diff → T-S2 로 이전 (sample-1 amber 3 / sample-2 carded 1 / sample-3 red 0 모두 fail)
- [x] reports.clean_report 의 PII 마스킹 적용 확인 (P-1~P-5) — `<PARTY_` placeholder 적용 + 회사명/전화번호 raw 누출 0
- [ ] 비용 추적: admin 대시보드의 per_api_stats 에서 4 API call 가산 확인 — D-84 (parse/classify/extract 가 `_upstage_call` 우회) 별도 follow-up

## Implementation pointer

- `sample_cli.py` 의 `_process_sample_real` 가 NotImplementedError. 본 task 에서 구현:
  - bm25/chroma 초기화 (services/retrieval/bm25_index.py 사용)
  - `analyze_to_clean_report(pdf_path, bm25, chroma)` 호출
  - parties = AnalysisResult.parties (회사명·근로자명 placeholder)
  - redact_report 로 추가 마스킹
  - reports INSERT
- iteration ≤3 = narrative diff mismatch 시 T-S2 호출 후 build_samples → 재호출
- 비용 예상: 3 sample × 4 API × ≤3 iteration. 1 cycle 약 1$ 추정

## Block reason — 본 task 는 staging

D-82 결정으로 controller-direct chain 자율 범위 밖. 시연 D-3 (2026-05-19) 매뉴얼 실행.
