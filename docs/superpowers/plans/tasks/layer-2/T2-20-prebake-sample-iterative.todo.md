---
name: T2-20-prebake-sample-iterative
layer: 2
spec_refs: [spec-15 §3.6, spec-5 P-1, spec-5 P-2, spec-5 P-3, spec-5 P-4, spec-5 P-5]
depends_on: [T2-14-run-pipeline, T1-25-sample-html-draft]
status: todo
---

# T2-20 — prebake CLI (sample PDF 3 → reports 영속 + narrative diff)

**Goal:** `prebake/sample_cli.py` (`python -m app.prebake.sample_cli`) — sample PDF 3건 (정상/주의/위법) → `analyze_to_clean_report` → `redact_report` (P-1~P-5) → reports INSERT (id = samples.prebaked_report_id) + narrative diff (§10.5 매트릭스 vs 실 출력) + 불일치 시 비-zero exit + `--rerun-only` idempotent.

## Files

- Create: `backend/src/app/prebake/__init__.py`, `backend/src/app/prebake/sample_cli.py`
- Create: `backend/src/app/prebake/narrative_diff.py` (§10.5 매트릭스 로딩 + diff 계산)
- Create: `backend/src/app/prebake/redact.py` (P-1~P-5 마스킹 룰)
- Create: `backend/tests/prebake/__init__.py`, `backend/tests/prebake/test_sample_cli.py`

## Acceptance test

```bash
# tests/prebake/test_sample_cli.py 가 호출
cd backend
uv run python -m app.prebake.sample_cli --workers=1
echo $?  # 0 이면 PASS

sqlite3 ../data/contract.db "SELECT COUNT(*) FROM reports WHERE id IN (SELECT prebaked_report_id FROM samples);"
# 3

# idempotent
uv run python -m app.prebake.sample_cli --rerun-only
sqlite3 ../data/contract.db "SELECT COUNT(*) FROM reports;"
# 3 (변경 없음)
```

```python
# tests/prebake/test_sample_cli.py
import subprocess
import pytest

def test_cli_run_inserts_3_reports(seeded_db, sample_pdfs):
    r = subprocess.run(["uv", "run", "python", "-m", "app.prebake.sample_cli", "--workers=1"],
                       capture_output=True, text=True, cwd="backend")
    assert r.returncode == 0, r.stderr
    cnt = _count_rows("reports")
    assert cnt == 3

def test_rerun_only_idempotent(seeded_db, sample_pdfs, prebaked_db):
    r = subprocess.run(["uv", "run", "python", "-m", "app.prebake.sample_cli", "--rerun-only"],
                       capture_output=True, text=True, cwd="backend")
    assert r.returncode == 0
    cnt = _count_rows("reports")
    assert cnt == 3  # 추가 없음

def test_narrative_diff_pass_for_aligned_sample(seeded_db, sample_pdfs):
    from app.prebake.narrative_diff import compute_diff
    expected = _load_matrix_for("sample-1-normal")
    actual = _analyze_sample("sample-1-normal")
    diff = compute_diff(expected, actual)
    assert diff.is_aligned()

def test_redact_p1_to_p5(monkeypatch):
    from app.prebake.redact import redact_report
    raw = '{"cards":[{"paragraphs":[{"text":"홍길동 010-1234-5678 123-45-67890"}]}]}'
    redacted = redact_report(raw, parties=["홍길동"])
    assert "010-1234-5678" not in redacted
    assert "123-45-67890" not in redacted

def test_max_3_iterations_then_fail(monkeypatch, seeded_db, sample_pdfs_misaligned):
    r = subprocess.run(["uv", "run", "python", "-m", "app.prebake.sample_cli", "--max-iterations=3"],
                       capture_output=True, text=True, cwd="backend")
    assert r.returncode != 0
    assert "narrative diff" in r.stderr.lower()
```

## DoD

- [ ] G-1: 5 test 통과
- [ ] G-2: 실 Upstage 호출 — `.env` 필수 (UPSTAGE_API_KEY)
- [ ] G-3: mypy strict + ruff clean
- [ ] G-4: spec-15 §3.6 단계 (2) iterative ≤3 + spec-5 P-1~P-5 마스킹 = redact 모듈에서 5 룰 모두 적용

## Implementation pointer

- spec-15 §3.6 단계 (2): sample 3건 → analyze → narrative diff → 불일치 시 sample HTML 미세조정 (T2-21 운영자) → 재 prebake. 3 iteration 후 미달이면 운영자 호출 + `.blocked.md` 발행
- spec-5 P-1~P-5: 5 마스킹 룰 (이름/전화/주민/카드/계좌)
- CLI 옵션: `--workers=N` (병렬, 기본 1), `--rerun-only` (이미 prebake 된 sample 은 skip), `--max-iterations=3`
- samples 테이블 (T0-08) 의 row 가 sample 입력 source — `prebaked_report_id` 가 NULL 이면 prebake 대상
- narrative diff = §10.5 매트릭스 (carded_clauses, summary keyword, risk_summary.total_clauses) 와 실 출력 비교
- 불일치 시 stderr 에 매트릭스 vs 실값 표 + exit 1
