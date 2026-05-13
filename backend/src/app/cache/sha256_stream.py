from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Protocol
from uuid import uuid4

CHUNK_SIZE: int = 64 * 1024


class _UploadReader(Protocol):
    async def read(self, n: int = ..., /) -> bytes: ...


async def _stream_and_hash(
    upload: _UploadReader, *, dest_dir: Path
) -> tuple[Path, str]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_dir / f"upload-{uuid4().hex}.tmp"
    hasher = hashlib.sha256()
    with tmp_path.open("wb") as f:
        while True:
            chunk = await upload.read(CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
            f.write(chunk)
    sha = hasher.hexdigest()
    final_path = dest_dir / f"{sha}.bin"
    tmp_path.replace(final_path)
    return final_path, sha
