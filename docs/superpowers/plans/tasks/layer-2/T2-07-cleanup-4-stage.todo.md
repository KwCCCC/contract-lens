---
name: T2-07-cleanup-4-stage
layer: 2
spec_refs: [spec-8 D-4]
depends_on: [T2-06-source-detect]
status: todo
---

# T2-07 — 4단 cleanup (성공 / cancel / 실패 / SIGTERM)

**Goal:** `pipeline/cleanup.py` 에 `cleanup_after_pipeline(job_id, outcome, tmp_path)` — outcome ∈ {"success","cancel","failed","sigterm"} 별로 (1) tmp 파일 삭제, (2) in-memory 분석 결과 해제 (caller 가 명시적 None 할당), (3) OptInStore TTL 영향 (success 시만 OptInStore.register, 그 외 무영향). 모든 분기에서 tmp 파일 unlink 보장.

## Files

- Create: `backend/src/app/pipeline/cleanup.py`
- Create: `backend/tests/pipeline/test_cleanup.py`

## Acceptance test

```python
# tests/pipeline/test_cleanup.py
import pytest
import tempfile
from pathlib import Path
from app.pipeline.cleanup import cleanup_after_pipeline, Outcome

def _make_tmp_file() -> Path:
    f = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    f.write(b"%PDF-1.4")
    f.close()
    return Path(f.name)

def test_cleanup_success_removes_tmp():
    p = _make_tmp_file()
    cleanup_after_pipeline("j-1", Outcome.SUCCESS, p)
    assert not p.exists()

def test_cleanup_cancel_removes_tmp():
    p = _make_tmp_file()
    cleanup_after_pipeline("j-2", Outcome.CANCEL, p)
    assert not p.exists()

def test_cleanup_failed_removes_tmp():
    p = _make_tmp_file()
    cleanup_after_pipeline("j-3", Outcome.FAILED, p)
    assert not p.exists()

def test_cleanup_sigterm_removes_tmp():
    p = _make_tmp_file()
    cleanup_after_pipeline("j-4", Outcome.SIGTERM, p)
    assert not p.exists()

def test_cleanup_idempotent_when_tmp_already_gone():
    p = _make_tmp_file()
    p.unlink()
    # 이미 사라진 tmp 파일에 대해 cleanup 호출 → 예외 없음
    cleanup_after_pipeline("j-5", Outcome.FAILED, p)

def test_cleanup_swallow_unlink_oserror(monkeypatch):
    p = _make_tmp_file()
    def boom(self):
        raise OSError("permission")
    monkeypatch.setattr(Path, "unlink", boom)
    # cleanup 은 raise 하지 않음 (best-effort)
    cleanup_after_pipeline("j-6", Outcome.FAILED, p)
```

## DoD

- [ ] G-1: 6 test 통과
- [ ] G-2: tmp file leak 0
- [ ] G-3: mypy strict + ruff clean. `Outcome` = enum
- [ ] G-4: spec-8 D-4 의 4 outcome 정확히 = `len(list(Outcome)) == 4`

## Implementation pointer

- spec-8 D-4: cleanup 책임 = tmp 파일 삭제 + 메모리 해제 + OptInStore 정책
- unlink 는 `missing_ok=True` 사용 (Python 3.8+)
- 모든 단계 try/except 로 swallow — cleanup 실패가 다음 pipeline 의 결과 영향 주지 않게
- OptInStore 의 register 는 호출자 (T2-18) 가 success outcome 직후 별도 수행 — cleanup 은 register 하지 않음 (단일 책임)
