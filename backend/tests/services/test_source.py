from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi import UploadFile

from app.services.source import (
    SourceKind,
    _detect_source_kind,
    _stream_and_hash,
)


def test_detect_pdf() -> None:
    assert _detect_source_kind("contract.pdf") == SourceKind.PDF


def test_detect_docx() -> None:
    assert _detect_source_kind("contract.docx") == SourceKind.DOCX


def test_detect_hwp() -> None:
    assert _detect_source_kind("contract.hwp") == SourceKind.HWP


def test_detect_hwpx() -> None:
    assert _detect_source_kind("contract.hwpx") == SourceKind.HWPX


def test_detect_image_png() -> None:
    assert _detect_source_kind("scan.png") == SourceKind.IMAGE


def test_detect_case_insensitive() -> None:
    assert _detect_source_kind("CONTRACT.PDF") == SourceKind.PDF


def test_detect_unknown_returns_unknown_enum() -> None:
    assert _detect_source_kind("contract.txt") == SourceKind.UNKNOWN


def test_detect_no_extension_returns_unknown() -> None:
    assert _detect_source_kind("contract") == SourceKind.UNKNOWN


@pytest.mark.asyncio
async def test_stream_and_hash_writes_tmp_and_returns_sha(tmp_path: Path) -> None:
    data = b"%PDF-1.4\nhello world"
    upload = UploadFile(filename="x.pdf", file=io.BytesIO(data))
    path, sha = await _stream_and_hash(upload, tmp_path)
    assert path.exists()
    assert path.read_bytes() == data
    assert len(sha) == 64


class _RaisingFile(io.BytesIO):
    def read(self, n: int | None = -1) -> bytes:
        raise OSError("boom")


@pytest.mark.asyncio
async def test_stream_and_hash_cleans_tmp_on_error(tmp_path: Path) -> None:
    upload = UploadFile(filename="x.pdf", file=_RaisingFile(b""))
    with pytest.raises(OSError):
        await _stream_and_hash(upload, tmp_path)
    assert list(tmp_path.iterdir()) == []
