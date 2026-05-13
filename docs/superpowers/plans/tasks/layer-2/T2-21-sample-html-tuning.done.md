---
name: T2-21-sample-html-tuning
layer: 2
spec_refs: [spec-15 §10.2]
depends_on: [T2-20-prebake-sample-iterative]
status: done
---

## D-82 (2026-05-13): staging 분리

본 task = 사람 단계 (HTML 미세조정). controller-direct chain 자율 범위 밖.
T2-20 의 인프라 (sample_cli mocked) 가 narrative diff 매트릭스 PASS = 본 task 의
HTML 수정 trigger 없음. 실 호출 시 mismatch 발생 시 staging T-S2 에서 사람 수행.

본 chain 산출물 = HTML 그대로 (T1-25 본문) + mocked narrative diff PASS.
실 narrative diff iteration = T-S2 (시연 D-3 후속 단계).

# T2-21 — sample HTML 3건 narrative 미세조정 (사람 단계)

**Goal:** T2-20 의 narrative diff 가 §10.5 매트릭스와 어긋날 때 sample HTML (`docs/samples/sample-{1,2,3}.html`) 의 조항 문구를 미세조정해 매트릭스에 수렴. iteration ≤3. 사람 단계 task — 자율 워크트리에서는 `.blocked.md` 자동 발행.

## Files

- Modify: `docs/samples/sample-1-normal.html`, `docs/samples/sample-2-caution.html`, `docs/samples/sample-3-illegal.html` (T1-25 가 초안 생성)
- Reference (수정 안 함): `docs/superpowers/specs/spec-15-domain-knowledge.md` §10.5 narrative 매트릭스

## Acceptance test

```bash
# T2-20 의 narrative diff 가 PASS = 본 task 의 acceptance
cd backend
uv run python -m app.prebake.sample_cli --workers=1
echo $?  # 0

# 매트릭스 일치 검증 (개별)
sqlite3 ../data/contract.db <<SQL
SELECT
  s.slug,
  json_extract(r.clean_report, '$.carded_clauses') AS carded,
  json_extract(r.clean_report, '$.risk_summary.overall') AS overall
FROM samples s
JOIN reports r ON r.id = s.prebaked_report_id
ORDER BY s.slug;
SQL

# 기대값 (§10.5):
#   sample-1-normal:  carded >= 3, overall = "low"
#   sample-2-caution: carded >= 5, overall = "medium"
#   sample-3-illegal: carded >= 6, overall = "high"
```

## DoD

- [ ] G-1: T2-20 의 narrative diff PASS (exit 0)
- [ ] G-2: §10.5 매트릭스 3 sample 의 carded/overall 기대값 1:1
- [ ] G-3: N/A (HTML 수정만, 코드/타입 검증 없음)
- [ ] G-4: spec-15 §10.2 narrative 표 의 행 3개 (sample-1/2/3) 와 실 reports 데이터 1:1

## Implementation pointer

- 본 task = 운영자 (사람) 단계. 자율 워크트리 실행 중 narrative diff 가 불일치 시 → `.blocked.md` 발행 → 사람이 HTML 수정 → T2-20 재실행
- 수정 가이드: `summary` 키워드가 매트릭스의 row 와 일치하도록 조항 문구 보강. 예) sample-3-illegal 이 `overall="high"` 가 안 나오면 위법 키워드 (최저시급 미달, 무단 해고, 손해배상 과다) 추가
- iteration ≤3: 3회 시도 후도 미달이면 운영자 호출 (담당자 검토 필요) — `.blocked.md` body 에 매트릭스 vs 실값 표 첨부
- 본 task 의 산출물은 코드가 아닌 HTML 콘텐츠 — git diff 에 .html 파일만 나타남

## Block reason (worker=controller-direct, 2026-05-13T12:00:52Z)

전제 task T2-20 block. T2-21 본문에 '본 task = 운영자 (사람) 단계. 자율 워크트리 실행 중 narrative diff 가 불일치 시 → .blocked.md 발행' 명시 = 자율 진행 불가 task. T2-20 unblock + prebake 실행 후 narrative diff 결과를 사람이 확인하여 HTML 미세조정해야 함.
