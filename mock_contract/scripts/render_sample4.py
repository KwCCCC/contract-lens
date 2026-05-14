"""Playwright 로 mock_contract/sample-4-complex.html 을 A/B 변형 PDF 로 렌더.

variant 별로 도장/사인 자산 폴더를 swap 한 임시 HTML 을 만든 후 PDF 출력.
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None  # type: ignore[assignment]

MOCK_DIR = Path(__file__).resolve().parent.parent
HTML_SRC = MOCK_DIR / "sample-4-complex.html"


def _swap_variant(html: str, variant: str) -> str:
    if variant == "A":
        return html
    return (
        html.replace("/sources/stamps/A/", f"/sources/stamps/{variant}/")
        .replace("/sources/signatures/A/", f"/sources/signatures/{variant}/")
    )


def render(variant: str) -> Path:
    if sync_playwright is None:  # pragma: no cover
        print(
            "FAIL playwright not installed. install: cd backend && uv sync --dev && uv run playwright install chromium",
            file=sys.stderr,
        )
        raise SystemExit(2)
    if not HTML_SRC.exists():
        raise SystemExit(f"FAIL HTML not found: {HTML_SRC}")
    pdf_path = MOCK_DIR / f"sample-4-complex-{variant}.pdf"
    html_text = _swap_variant(HTML_SRC.read_text(encoding="utf-8"), variant)

    with tempfile.TemporaryDirectory(dir=MOCK_DIR) as tmpdir:
        tmp_html = Path(tmpdir) / "sample-4-complex.html"
        tmp_html.write_text(html_text, encoding="utf-8")
        for sub in ["fonts", "sources"]:
            src = MOCK_DIR / sub
            dst = Path(tmpdir) / sub
            if src.exists():
                shutil.copytree(src, dst)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                page.goto(tmp_html.as_uri())
                # scale=0.72: 본문 분량이 A4 2페이지에 딱 맞도록 축소
                page.pdf(path=str(pdf_path), format="A4", print_background=True, scale=0.72)
                page.close()
            finally:
                browser.close()
    print(f"OK {pdf_path.name} ({pdf_path.stat().st_size} bytes)")
    return pdf_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="sample-4 PDF 렌더 (A/B 변형)")
    parser.add_argument("--variant", choices=["A", "B"], default="A")
    args = parser.parse_args(argv)
    render(args.variant)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
