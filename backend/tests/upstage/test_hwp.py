from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from app.upstage import hwp as hwp_module
from app.upstage.errors import UpstageError
from app.upstage.hwp import HWP_LARGE_LIMIT, HWP_SMALL_LIMIT, convert_hwp


def test_size_limit_constants() -> None:
    assert HWP_SMALL_LIMIT == 5 * 1024 * 1024
    assert HWP_LARGE_LIMIT == 10 * 1024 * 1024


def test_convert_hwp_signature() -> None:
    sig = inspect.signature(convert_hwp)
    assert sig.parameters["file_path"].annotation is Path
    assert sig.return_annotation is Path


async def test_convert_hwp_oversize_raises(tmp_path: Path) -> None:
    big = tmp_path / "big.hwp"
    big.write_bytes(b"\x00" * (HWP_LARGE_LIMIT + 1))
    with pytest.raises(UpstageError):
        await convert_hwp(big)


async def test_convert_hwp_small_uses_direct_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    small = tmp_path / "s.hwp"
    small.write_bytes(b"\x00" * 1024)
    called = {"direct": 0, "libre": 0}

    async def fake_direct(p: Path) -> Path:
        called["direct"] += 1
        out = p.with_suffix(".pdf")
        out.write_bytes(b"%PDF")
        return out

    async def fake_libre(p: Path) -> Path:
        called["libre"] += 1
        out = p.with_suffix(".pdf")
        out.write_bytes(b"%PDF")
        return out

    monkeypatch.setattr(hwp_module, "_convert_direct", fake_direct)
    monkeypatch.setattr(hwp_module, "_convert_via_libreoffice", fake_libre)
    await convert_hwp(small)
    assert called["direct"] == 1
    assert called["libre"] == 0


async def test_convert_hwp_medium_uses_libreoffice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    med = tmp_path / "m.hwp"
    med.write_bytes(b"\x00" * (HWP_SMALL_LIMIT + 1024))
    called = {"libre": 0}

    async def fake_libre(p: Path) -> Path:
        called["libre"] += 1
        out = p.with_suffix(".pdf")
        out.write_bytes(b"%PDF")
        return out

    monkeypatch.setattr(hwp_module, "_convert_via_libreoffice", fake_libre)
    await convert_hwp(med)
    assert called["libre"] == 1


async def test_convert_hwp_phase2_rejects_non_pdf(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    small = tmp_path / "s.hwp"
    small.write_bytes(b"\x00" * 1024)

    async def fake_direct(p: Path) -> Path:
        out = p.with_suffix(".pdf")
        out.write_bytes(b"not a pdf")
        return out

    monkeypatch.setattr(hwp_module, "_convert_direct", fake_direct)
    with pytest.raises(UpstageError):
        await convert_hwp(small)
