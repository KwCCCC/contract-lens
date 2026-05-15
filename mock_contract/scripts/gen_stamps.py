"""Pillow 로 한국 도장/사인 PNG 자산을 코드 자동 생성."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

STAMP_RED = (200, 16, 46, 255)
DEFAULT_FONT = Path(__file__).resolve().parent.parent / "fonts" / "Gaegu-Regular.ttf"


def generate_stamp(
    text: str,
    out_path: Path,
    size: int = 200,
    blur_radius: float = 0.5,
    alpha: int = 217,
) -> None:
    """원형 도장 PNG 생성. 빨강 + 약한 blur + 반투명."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = size // 12
    draw.ellipse(
        (margin, margin, size - margin, size - margin),
        outline=STAMP_RED,
        width=max(3, size // 50),
    )
    font_size = max(12, size // 7)
    font = ImageFont.truetype(str(DEFAULT_FONT), font_size)
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    draw.text(
        ((size - text_w) // 2, (size - text_h) // 2 - bbox[1]),
        text,
        fill=STAMP_RED,
        font=font,
    )
    if blur_radius > 0:
        img = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    if alpha < 255:
        r, g, b, a = img.split()
        a = a.point(lambda p: int(p * (alpha / 255)))
        img = Image.merge("RGBA", (r, g, b, a))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


SIGN_INK = (34, 34, 34, 255)


def generate_signature(
    name: str,
    out_path: Path,
    width: int = 300,
    height: int = 80,
    font_size: int = 48,
) -> None:
    """한글 손글씨 폰트로 사인 PNG 생성."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(DEFAULT_FONT), font_size)
    bbox = draw.textbbox((0, 0), name, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    draw.text(
        ((width - text_w) // 2, (height - text_h) // 2 - bbox[1]),
        name,
        fill=SIGN_INK,
        font=font,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def _generate_a_variant(out_root: Path) -> None:
    stamps_dir = out_root / "stamps" / "A"
    sigs_dir = out_root / "signatures" / "A"
    generate_stamp("(주)스타티오", stamps_dir / "company.png", size=180)
    generate_stamp("김민수", stamps_dir / "ceo.png", size=140)
    generate_stamp("김민수", stamps_dir / "ceo-table.png", size=120)
    generate_stamp("인사부장", stamps_dir / "hr-manager.png", size=130)
    generate_stamp("관리부", stamps_dir / "admin.png", size=110)
    generate_stamp("확인", stamps_dir / "confirmed.png", size=90)
    generate_signature("김민수", sigs_dir / "ceo.png", width=240, height=70)
    generate_signature("이지영", sigs_dir / "employee.png", width=240, height=70)
    generate_signature("박지훈", sigs_dir / "hr-manager.png", width=220, height=65)
    generate_signature("최영수", sigs_dir / "witness.png", width=220, height=65)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="sample-4 도장/사인 PNG 자산 일괄 생성 (A 변형)")
    parser.add_argument(
        "--out-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "sources",
        help="자산 출력 루트 (default: mock_contract/sources/)",
    )
    args = parser.parse_args(argv)
    _generate_a_variant(args.out_root)
    print(f"OK 10 PNG generated under {args.out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
