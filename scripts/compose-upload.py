"""mockup 캡처에 production 부분을 잘라 이어붙여 docs/mockups/demo/*.png 갱신."""
from __future__ import annotations
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "docs" / "mockups" / "demo"
TMP = ROOT / "docs" / "mockups" / ".tmp"


def compose(top_path: Path, prod_path: Path, cut_txt: Path, out_path: Path) -> None:
    top = Image.open(top_path).convert("RGB")
    prod_raw_w = Image.open(prod_path).width
    prod = Image.open(prod_path).convert("RGB")
    cut_px = int(cut_txt.read_text().strip())

    if top.width != prod.width:
        new_h = round(prod.height * top.width / prod.width)
        prod = prod.resize((top.width, new_h), Image.LANCZOS)
        cut_px = round(cut_px * top.width / prod_raw_w)

    bottom = prod.crop((0, cut_px, prod.width, prod.height))
    out = Image.new("RGB", (top.width, top.height + bottom.height), "white")
    out.paste(top, (0, 0))
    out.paste(bottom, (0, top.height))
    out.save(out_path, optimize=True)
    print(f"wrote {out_path} ({out.width}x{out.height})")


# 1. 업로드 화면
compose(
    TMP / "01-upload-top.png",
    TMP / "01-upload-prod.png",
    TMP / "01-upload-cut.txt",
    DEMO / "01-upload.png",
)

# 2. 리포트 화면 (mockup top + production '이 계약서, 이미 서명하셨나요?' 부터)
report_top = TMP / "07-report-top.png"
report_prod = TMP / "07-report-prod.png"
report_cut = TMP / "07-report-cut.txt"
if report_top.exists() and report_prod.exists() and report_cut.exists():
    compose(report_top, report_prod, report_cut, DEMO / "07-report.png")
else:
    print("skip 07-report compose (prod 또는 mockup top 캡처 없음)")
