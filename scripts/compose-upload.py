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

# 2. 리포트 화면 (mockup top + admin-cta-panel 을 risk-list 컬럼 위치에 paste)
import json

report_top_p = TMP / "07-report-top.png"
report_cta_p = TMP / "07-report-cta.png"
risklist_p = TMP / "07-report-risklist.json"
if report_top_p.exists() and report_cta_p.exists():
    top = Image.open(report_top_p).convert("RGB")
    cta = Image.open(report_cta_p).convert("RGB")

    if risklist_p.exists():
        rl = json.loads(risklist_p.read_text())
        target_w = round(rl["width"])
        target_x = round(rl["left"])
    else:
        target_w = top.width // 2
        target_x = (top.width - target_w) // 2

    if cta.width != target_w:
        new_h = round(cta.height * target_w / cta.width)
        cta = cta.resize((target_w, new_h), Image.LANCZOS)

    pad_top = 32   # mockup 마지막 카드와 cta 사이 여백
    pad_bottom = 48
    canvas_h = top.height + pad_top + cta.height + pad_bottom
    out = Image.new("RGB", (top.width, canvas_h), (245, 246, 248))
    out.paste(top, (0, 0))
    out.paste(cta, (target_x, top.height + pad_top))
    out_path = DEMO / "07-report.png"
    out.save(out_path, optimize=True)
    print(f"wrote {out_path} ({out.width}x{out.height}) cta@x={target_x} w={target_w}")
else:
    print("skip 07-report compose (cta panel 또는 mockup top 캡처 없음)")
