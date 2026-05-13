from __future__ import annotations

import contextlib
import hashlib
from enum import StrEnum
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile


class SourceKind(StrEnum):
    PDF = "pdf"
    HWP = "hwp"
    HWPX = "hwpx"
    DOCX = "docx"
    IMAGE = "image"
    UNKNOWN = "unknown"


_EXT_TO_KIND: dict[str, SourceKind] = {
    ".pdf": SourceKind.PDF,
    ".hwp": SourceKind.HWP,
    ".hwpx": SourceKind.HWPX,
    ".docx": SourceKind.DOCX,
    ".png": SourceKind.IMAGE,
    ".jpg": SourceKind.IMAGE,
    ".jpeg": SourceKind.IMAGE,
}


def _detect_source_kind(filename: str) -> SourceKind:
    suffix = Path(filename).suffix.lower()
    return _EXT_TO_KIND.get(suffix, SourceKind.UNKNOWN)


async def _stream_and_hash(
    upload: UploadFile, dest_dir: Path
) -> tuple[Path, str]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(upload.filename or "").suffix.lower() or ".bin"
    tmp_path = dest_dir / f"{uuid4().hex}{suffix}"
    hasher = hashlib.sha256()
    try:
        with tmp_path.open("wb") as out:
            while chunk := await upload.read(64 * 1024):
                hasher.update(chunk)
                out.write(chunk)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            tmp_path.unlink()
        raise
    return tmp_path, hasher.hexdigest()
