from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path

import pytest

from app.cache.sha256_stream import CHUNK_SIZE, _stream_and_hash


class FakeUpload:
    def __init__(self, data: bytes, filename: str = "sample.pdf") -> None:
        self._buf = BytesIO(data)
        self.filename = filename

    async def read(self, n: int = -1) -> bytes:
        return self._buf.read(n if n > 0 else None)


@pytest.mark.asyncio
async def test_stream_writes_to_disk_and_returns_sha(tmp_path: Path) -> None:
    data = b"hello contract magnifier" * 1000
    expected = hashlib.sha256(data).hexdigest()
    upload = FakeUpload(data)
    path, sha = await _stream_and_hash(upload, dest_dir=tmp_path)
    assert path.exists()
    assert path.read_bytes() == data
    assert sha == expected


@pytest.mark.asyncio
async def test_chunked_stream_large_file(tmp_path: Path) -> None:
    data = b"x" * (CHUNK_SIZE * 3 + 17)
    expected = hashlib.sha256(data).hexdigest()
    upload = FakeUpload(data)
    path, sha = await _stream_and_hash(upload, dest_dir=tmp_path)
    assert sha == expected
    assert path.stat().st_size == len(data)


@pytest.mark.asyncio
async def test_returns_tuple_path_str(tmp_path: Path) -> None:
    upload = FakeUpload(b"data")
    result = await _stream_and_hash(upload, dest_dir=tmp_path)
    assert isinstance(result, tuple)
    assert isinstance(result[0], Path)
    assert isinstance(result[1], str)
    assert len(result[1]) == 64


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "size",
    [0, 1, CHUNK_SIZE - 1, CHUNK_SIZE, CHUNK_SIZE + 1, CHUNK_SIZE * 2],
)
async def test_size_boundaries_roundtrip(tmp_path: Path, size: int) -> None:
    data = bytes((i % 251) for i in range(size))
    expected = hashlib.sha256(data).hexdigest()
    upload = FakeUpload(data)
    path, sha = await _stream_and_hash(upload, dest_dir=tmp_path)
    assert sha == expected
    assert path.read_bytes() == data
    assert path.name == f"{expected}.bin"


@pytest.mark.asyncio
async def test_final_path_is_sha_bin(tmp_path: Path) -> None:
    data = b"contract"
    expected = hashlib.sha256(data).hexdigest()
    upload = FakeUpload(data)
    path, sha = await _stream_and_hash(upload, dest_dir=tmp_path)
    assert path == tmp_path / f"{expected}.bin"
    assert sha == expected
