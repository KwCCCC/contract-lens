---
name: T2-06-source-detect
layer: 2
spec_refs: [spec-8 §5.2]
depends_on: [T1-14-sha256-stream]
status: todo
---

# T2-06 — Source kind 감지 + _stream_and_hash 안전판

**Goal:** `pipeline/source.py` 에 `_detect_source_kind(filename: str) -> Literal["pdf","docx","hwp","hwpx"]` (확장자 기반) + UNKNOWN 시 사전 422 (HTTP error 가 아니라 ValueError, Layer 3 가 매핑) + `_stream_and_hash(upload, dest_dir)` (T1-14 sha256_stream + 내부 except 로 tmp file cleanup).

## Files

- Create: `backend/src/app/pipeline/source.py`
- Create: `backend/tests/pipeline/test_source.py`
- Create: `backend/tests/pipeline/fixtures/sample.pdf` (1KB 더미 PDF — `%PDF-1.4\n` 헤더만)

## Acceptance test

```python
# tests/pipeline/test_source.py
import io
import pytest
import tempfile
from pathlib import Path
from app.pipeline.source import _detect_source_kind, _stream_and_hash, UnsupportedSourceKind

def test_detect_pdf():
    assert _detect_source_kind("contract.pdf") == "pdf"

def test_detect_docx():
    assert _detect_source_kind("contract.docx") == "docx"

def test_detect_hwp():
    assert _detect_source_kind("contract.hwp") == "hwp"

def test_detect_hwpx():
    assert _detect_source_kind("contract.hwpx") == "hwpx"

def test_detect_case_insensitive():
    assert _detect_source_kind("CONTRACT.PDF") == "pdf"

def test_detect_unknown_raises():
    with pytest.raises(UnsupportedSourceKind):
        _detect_source_kind("contract.txt")

def test_detect_no_extension_raises():
    with pytest.raises(UnsupportedSourceKind):
        _detect_source_kind("contract")

@pytest.mark.asyncio
async def test_stream_and_hash_writes_tmp_and_returns_sha():
    data = b"%PDF-1.4\nhello world"
    upload = _FakeUpload(filename="x.pdf", data=data)
    with tempfile.TemporaryDirectory() as td:
        path, sha = await _stream_and_hash(upload, Path(td))
        assert path.exists()
        assert len(sha) == 64

@pytest.mark.asyncio
async def test_stream_and_hash_cleans_tmp_on_error():
    upload = _FakeUploadRaising(filename="x.pdf")
    with tempfile.TemporaryDirectory() as td:
        with pytest.raises(IOError):
            await _stream_and_hash(upload, Path(td))
        assert list(Path(td).iterdir()) == []
```

## DoD

- [ ] G-1: 9 test 통과
- [ ] G-2: tmp file leak 0 (except 정합)
- [ ] G-3: mypy strict + ruff clean. `UnsupportedSourceKind(ValueError)` 별도 클래스
- [ ] G-4: spec-8 §5.2 의 4 확장자 정확히 — `Literal["pdf","docx","hwp","hwpx"]` 1군데 정의

## Implementation pointer

- spec-8 §5.2: 확장자 화이트리스트 = 4종. UNKNOWN = 422 (Layer 3 endpoint 가 ValueError 잡아서 422 응답)
- `_stream_and_hash`: try/finally 에서 tmp file unlink — write 도중 cancel 시에도 안전
- `_FakeUpload` 는 conftest 의 mock — `async def read(n: int) -> bytes` 시그니처 (FastAPI UploadFile 인터페이스)
