import asyncio
import shutil
from pathlib import Path

from app.config import get_settings

LIBREOFFICE_TIMEOUT: float = 60.0
SIGTERM_GRACE: float = 5.0


def _resolve_binary() -> str:
    settings = get_settings()
    path = settings.libreoffice_path
    if path:
        return path
    for candidate in ("libreoffice", "soffice"):
        resolved = shutil.which(candidate)
        if resolved:
            return resolved
    raise RuntimeError("LibreOffice 바이너리를 찾을 수 없습니다")


async def _terminate_then_kill(proc: asyncio.subprocess.Process) -> None:
    proc.terminate()
    try:
        await asyncio.wait_for(proc.wait(), timeout=SIGTERM_GRACE)
    except TimeoutError:
        proc.kill()
        await proc.wait()


async def convert_doc(file_path: Path) -> Path:
    binary = _resolve_binary()
    outdir = file_path.parent
    proc = await asyncio.create_subprocess_exec(
        binary,
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        str(outdir),
        str(file_path),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        await asyncio.wait_for(proc.wait(), timeout=LIBREOFFICE_TIMEOUT)
    except TimeoutError as exc:
        await _terminate_then_kill(proc)
        raise TimeoutError(
            f"LibreOffice 변환 시간 초과 ({LIBREOFFICE_TIMEOUT}s)"
        ) from exc

    if proc.returncode != 0:
        stderr_data = b""
        if proc.stderr is not None:
            stderr_data = await proc.stderr.read()
        raise RuntimeError(
            f"LibreOffice 변환 실패 (rc={proc.returncode}): "
            f"{stderr_data.decode(errors='ignore')[:500]}"
        )

    output = file_path.with_suffix(".pdf")
    if not output.exists():
        raise RuntimeError(f"LibreOffice 변환 결과 PDF 가 없습니다: {output}")
    return output


async def warmup_libreoffice() -> None:
    binary = _resolve_binary()
    proc = await asyncio.create_subprocess_exec(
        binary,
        "--headless",
        "--terminate_after_init",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        await asyncio.wait_for(proc.wait(), timeout=LIBREOFFICE_TIMEOUT)
    except TimeoutError:
        await _terminate_then_kill(proc)
