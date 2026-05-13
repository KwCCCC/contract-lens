from __future__ import annotations

import asyncio
import inspect
from pathlib import Path
from typing import Any

import pytest

from app.upstage import libreoffice as libreoffice_module
from app.upstage.libreoffice import (
    LIBREOFFICE_TIMEOUT,
    convert_doc,
    warmup_libreoffice,
)


def test_timeout_constant() -> None:
    assert LIBREOFFICE_TIMEOUT == 60.0


def test_convert_doc_signature() -> None:
    sig = inspect.signature(convert_doc)
    assert sig.parameters["file_path"].annotation is Path
    assert sig.return_annotation is Path


async def test_convert_doc_calls_libreoffice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = tmp_path / "sample.docx"
    src.write_bytes(b"PK stub")
    captured: dict[str, Any] = {}

    async def fake_exec(*args: Any, **kw: Any) -> Any:
        captured["args"] = args

        class P:
            returncode = 0
            stderr = None

            async def wait(self) -> int:
                return 0

            async def communicate(self) -> tuple[bytes, bytes]:
                return (b"", b"")

            def terminate(self) -> None:
                pass

            def kill(self) -> None:
                pass

        out = src.with_suffix(".pdf")
        out.write_bytes(b"%PDF stub")
        return P()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_exec)
    result = await convert_doc(src)
    assert result.suffix == ".pdf"
    binary = str(captured["args"][0])
    assert "libreoffice" in binary or "soffice" in binary


async def test_convert_doc_timeout_sigterm(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = tmp_path / "sample.docx"
    src.write_bytes(b"PK stub")

    async def fake_exec(*args: Any, **kw: Any) -> Any:
        class P:
            returncode: int | None = None
            terminated = False
            killed = False
            stderr = None

            async def wait(self) -> int:
                if self.killed:
                    return -9
                await asyncio.sleep(10)
                return 0

            def terminate(self) -> None:
                self.terminated = True

            def kill(self) -> None:
                self.killed = True

        return P()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_exec)
    monkeypatch.setattr(libreoffice_module, "LIBREOFFICE_TIMEOUT", 0.1)
    monkeypatch.setattr(libreoffice_module, "SIGTERM_GRACE", 0.1)
    with pytest.raises(TimeoutError):
        await convert_doc(src)


async def test_warmup_calls_libreoffice(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    async def fake_exec(*args: Any, **kw: Any) -> Any:
        captured["args"] = args

        class P:
            returncode = 0
            stderr = None

            async def wait(self) -> int:
                return 0

            def terminate(self) -> None:
                pass

            def kill(self) -> None:
                pass

        return P()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_exec)
    await warmup_libreoffice()
    assert "--headless" in captured["args"]
    assert "--terminate_after_init" in captured["args"]
