from pathlib import Path

from app.upstage.errors import UpstageError
from app.upstage.libreoffice import convert_doc

HWP_SMALL_LIMIT: int = 5 * 1024 * 1024
HWP_LARGE_LIMIT: int = 10 * 1024 * 1024

_PDF_HEADER = b"%PDF"


def _phase1_validate(file_path: Path) -> None:
    size = file_path.stat().st_size
    if size == 0:
        raise UpstageError("hwp_empty: 빈 파일")
    with file_path.open("rb") as f:
        head = f.read(4)
    if head.startswith(_PDF_HEADER):
        raise UpstageError("hwp_invalid_header: 이미 PDF 인 입력")


def _phase2_validate(pdf_path: Path) -> None:
    if not pdf_path.exists():
        raise UpstageError(f"hwp_post_convert_missing: {pdf_path}")
    with pdf_path.open("rb") as f:
        head = f.read(4)
    if not head.startswith(_PDF_HEADER):
        raise UpstageError("hwp_post_convert_invalid: 변환된 파일이 PDF 가 아님")


async def _convert_direct(file_path: Path) -> Path:
    return await _convert_via_libreoffice(file_path)


async def _convert_via_libreoffice(file_path: Path) -> Path:
    return await convert_doc(file_path)


async def convert_hwp(file_path: Path) -> Path:
    size = file_path.stat().st_size
    if size > HWP_LARGE_LIMIT:
        raise UpstageError(
            f"hwp_oversize: {size} bytes > {HWP_LARGE_LIMIT} bytes limit"
        )

    _phase1_validate(file_path)

    if size <= HWP_SMALL_LIMIT:
        result = await _convert_direct(file_path)
    else:
        result = await _convert_via_libreoffice(file_path)

    _phase2_validate(result)
    return result
