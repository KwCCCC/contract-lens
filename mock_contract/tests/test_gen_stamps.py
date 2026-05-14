"""gen_stamps.py — Pillow 도장/사인 PNG 생성기 단위 테스트."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from gen_stamps import generate_signature, generate_stamp
from PIL import Image


def test_generate_stamp_creates_transparent_png(tmp_path: Path) -> None:
    out = tmp_path / "company.png"
    generate_stamp(text="(주)스타티오", out_path=out, size=200)
    assert out.exists()
    img = Image.open(out)
    assert img.mode == "RGBA"
    assert img.size == (200, 200)
    assert img.getpixel((0, 0))[3] == 0


def test_generate_stamp_has_red_pixels(tmp_path: Path) -> None:
    out = tmp_path / "company.png"
    generate_stamp(text="(주)스타티오", out_path=out, size=200)
    img = Image.open(out)
    pixels = img.load()
    red_count = sum(
        1
        for x in range(img.size[0])
        for y in range(img.size[1])
        if pixels[x, y][3] > 0 and pixels[x, y][0] > 150 and pixels[x, y][1] < 100
    )
    assert red_count > 100


def test_generate_signature_creates_transparent_png(tmp_path: Path) -> None:
    out = tmp_path / "ceo.png"
    generate_signature(name="김민수", out_path=out, width=300, height=80)
    assert out.exists()
    img = Image.open(out)
    assert img.mode == "RGBA"
    assert img.size == (300, 80)
    assert img.getpixel((0, 0))[3] == 0


def test_generate_signature_has_dark_pixels(tmp_path: Path) -> None:
    out = tmp_path / "ceo.png"
    generate_signature(name="김민수", out_path=out, width=300, height=80)
    img = Image.open(out)
    pixels = img.load()
    dark_count = sum(
        1
        for x in range(img.size[0])
        for y in range(img.size[1])
        if pixels[x, y][3] > 0 and sum(pixels[x, y][:3]) < 200
    )
    assert dark_count > 50


def test_cli_generates_all_assets(tmp_path: Path) -> None:
    script = Path(__file__).resolve().parents[1] / "scripts" / "gen_stamps.py"
    result = subprocess.run(
        [sys.executable, str(script), "--out-root", str(tmp_path / "out")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    out_root = tmp_path / "out"
    expected = [
        "stamps/A/company.png",
        "stamps/A/ceo.png",
        "stamps/A/ceo-table.png",
        "signatures/A/ceo.png",
        "signatures/A/employee.png",
    ]
    for rel in expected:
        assert (out_root / rel).exists(), f"missing: {rel}"
