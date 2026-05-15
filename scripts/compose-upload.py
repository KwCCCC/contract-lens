"""mockup 상단 컷 + production 하단을 세로로 결합해 docs/mockups/demo/01-upload.png 생성."""
from __future__ import annotations
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "docs" / "mockups" / "demo"
TMP = ROOT / "docs" / "mockups" / ".tmp"

top = Image.open(TMP / "01-upload-top.png").convert("RGB")
prod = Image.open(TMP / "01-upload-prod.png").convert("RGB")
cut_px = int((TMP / "01-upload-cut.txt").read_text().strip())

if top.width != prod.width:
    new_h = round(prod.height * top.width / prod.width)
    prod = prod.resize((top.width, new_h), Image.LANCZOS)
    cut_px = round(cut_px * top.width / Image.open(TMP / "01-upload-prod.png").width)

bottom = prod.crop((0, cut_px, prod.width, prod.height))
out = Image.new("RGB", (top.width, top.height + bottom.height), "white")
out.paste(top, (0, 0))
out.paste(bottom, (0, top.height))
out_path = DEMO / "01-upload.png"
out.save(out_path, optimize=True)
print(f"wrote {out_path} ({out.width}x{out.height})")
