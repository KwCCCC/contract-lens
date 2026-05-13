"""Sample PDF 빌드 도구 (spec-15 §10.4).

dual mode:
  --use-existing (default): data/seeds/samples/sources/ 에서 backend/seed/sample_pdfs/ 로 복사
  --build: Playwright headless Chromium 로 backend/seed/samples/*.html → PDF 빌드

usage:
  python -m backend.scripts.build_samples
  python -m backend.scripts.build_samples --build
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLES_YAML = REPO_ROOT / "backend" / "seed" / "samples.yaml"
SOURCE_PDF_DIR = REPO_ROOT / "data" / "seeds" / "samples" / "sources"
SAMPLES_HTML_DIR = REPO_ROOT / "backend" / "seed" / "samples"
OUT_DIR = REPO_ROOT / "backend" / "seed" / "sample_pdfs"

SAMPLE_IDS = ("sample-1-normal", "sample-2-warn", "sample-3-violation")
SAMPLE_IDS_BUILD = SAMPLE_IDS + ("sample-4-live",)


def _use_existing() -> int:
    if not SOURCE_PDF_DIR.exists():
        print(f"FAIL source dir not found: {SOURCE_PDF_DIR}", file=sys.stderr)
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    missing: list[str] = []
    for sid in SAMPLE_IDS:
        src = SOURCE_PDF_DIR / f"{sid}.pdf"
        dst = OUT_DIR / f"{sid}.pdf"
        if not src.exists():
            missing.append(str(src))
            continue
        shutil.copyfile(src, dst)
        print(f"OK {sid}.pdf ({dst.stat().st_size} bytes)")
    if missing:
        print(f"FAIL missing source PDFs: {missing}", file=sys.stderr)
        return 1
    return 0


def _build_with_playwright() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "FAIL playwright not installed. install: uv add --dev playwright && "
            "playwright install chromium",
            file=sys.stderr,
        )
        return 2
    if not SAMPLES_HTML_DIR.exists():
        print(f"FAIL HTML dir not found: {SAMPLES_HTML_DIR}", file=sys.stderr)
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for sid in SAMPLE_IDS_BUILD:
                html = SAMPLES_HTML_DIR / f"{sid}.html"
                if not html.exists():
                    print(f"FAIL missing HTML: {html}", file=sys.stderr)
                    return 1
                page = browser.new_page()
                page.goto(html.as_uri())
                pdf_path = OUT_DIR / f"{sid}.pdf"
                page.pdf(path=str(pdf_path), format="A4")
                page.close()
                print(f"OK {sid}.pdf ({pdf_path.stat().st_size} bytes)")
        finally:
            browser.close()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build sample PDFs (spec-15 §10.4)")
    parser.add_argument(
        "--build",
        action="store_true",
        help="Playwright 로 HTML→PDF 빌드 (default: --use-existing)",
    )
    parser.add_argument(
        "--use-existing",
        action="store_true",
        help="data/seeds/samples/sources/ 에서 복사 (default)",
    )
    args = parser.parse_args(argv)
    if args.build:
        return _build_with_playwright()
    return _use_existing()


if __name__ == "__main__":
    raise SystemExit(main())
