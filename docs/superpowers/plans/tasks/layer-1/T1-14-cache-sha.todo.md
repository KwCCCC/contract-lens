---
name: T1-14-cache-sha
layer: 1
spec_refs: [spec-4 §3.4]
depends_on: [T0-06-sqlmodel-base]
status: todo
---

# T1-14 — UploadFile stream-to-disk + incremental sha256

**Goal:** `cache/sha256_stream.py` 의 `_stream_and_hash(upload) -> tuple[Path, str]` — UploadFile chunk 단위로 임시 파일에 저장하면서 hashlib.sha256 incremental 계산.

## Files

- Create: `backend/src/app/cache/__init__.py`, `backend/src/app/cache/sha256_stream.py`, `backend/tests/cache/__init__.py`, `backend/tests/cache/test_sha256_stream.py`

## Acceptance test

```python
# tests/cache/test_sha256_stream.py
import hashlib, pytest
from pathlib import Path
from io import BytesIO
from app.cache.sha256_stream import _stream_and_hash, CHUNK_SIZE

class FakeUpload:
    def __init__(self, data: bytes, filename: str = 'sample.pdf'):
        self._buf = BytesIO(data)
        self.filename = filename
    async def read(self, n=-1):
        return self._buf.read(n if n > 0 else None)

@pytest.mark.asyncio
async def test_stream_writes_to_disk_and_returns_sha(tmp_path):
    data = b'hello contract magnifier' * 1000
    expected = hashlib.sha256(data).hexdigest()
    upload = FakeUpload(data)
    path, sha = await _stream_and_hash(upload, dest_dir=tmp_path)
    assert path.exists()
    assert path.read_bytes() == data
    assert sha == expected

@pytest.mark.asyncio
async def test_chunked_stream_large_file(tmp_path):
    data = b'x' * (CHUNK_SIZE * 3 + 17)
    expected = hashlib.sha256(data).hexdigest()
    upload = FakeUpload(data)
    path, sha = await _stream_and_hash(upload, dest_dir=tmp_path)
    assert sha == expected
    assert path.stat().st_size == len(data)

@pytest.mark.asyncio
async def test_returns_tuple_path_str(tmp_path):
    upload = FakeUpload(b'data')
    result = await _stream_and_hash(upload, dest_dir=tmp_path)
    assert isinstance(result, tuple)
    assert isinstance(result[0], Path)
    assert isinstance(result[1], str)
    assert len(result[1]) == 64  # sha256 hex
```

## DoD

- [ ] G-1: 3 test 통과
- [ ] G-2: 다양한 크기 (0 byte / 1 byte / CHUNK_SIZE 경계 / large) round-trip test 통과
- [ ] G-3: mypy strict + ruff clean. UploadFile 은 `Protocol` 또는 `starlette.datastructures.UploadFile`
- [ ] G-4: spec-4 §3.4 — incremental hash + stream-to-disk (전체 파일을 메모리에 로드 금지) 검증. 큰 파일에서도 RSS 가 CHUNK_SIZE 이내 (smoke test 로 확인)

## Implementation pointer

- spec-4 §3.4: 메모리에 전체 파일 로드 금지 — chunk 단위 읽기 + hashlib.sha256 의 `update()` 누적 호출
- `CHUNK_SIZE: int = 64 * 1024` (64KB)
- `_stream_and_hash(upload, *, dest_dir: Path) -> tuple[Path, str]`:
  - tmp 파일 = `dest_dir / f'upload-{uuid4().hex}.tmp'`
  - `hasher = hashlib.sha256()`
  - while True: chunk = await upload.read(CHUNK_SIZE); if not chunk: break; hasher.update(chunk); f.write(chunk)
  - sha = hasher.hexdigest()
  - 최종 파일명을 `f'{sha}.bin'` 으로 rename (cache key 와 일치)
  - return (final_path, sha)
- UploadFile protocol: `async def read(self, n: int) -> bytes` 만 필요
