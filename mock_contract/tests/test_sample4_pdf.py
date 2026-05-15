"""sample-4 PDF 렌더 결과 검증."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader

MOCK_DIR = Path(__file__).resolve().parents[1]
SCRIPT = MOCK_DIR / "scripts" / "render_sample4.py"


def _run_render(variant: str) -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--variant", variant],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("variant", ["A", "B"])
def test_render_produces_two_page_pdf(variant: str) -> None:
    _run_render(variant)
    pdf_path = MOCK_DIR / f"sample-4-complex-{variant}.pdf"
    assert pdf_path.exists()
    reader = PdfReader(str(pdf_path))
    assert len(reader.pages) == 2


@pytest.mark.parametrize("variant", ["A", "B"])
def test_render_pdf_contains_dummy_text(variant: str) -> None:
    _run_render(variant)
    pdf_path = MOCK_DIR / f"sample-4-complex-{variant}.pdf"
    reader = PdfReader(str(pdf_path))
    full_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    normalized = "".join(full_text.split())
    for keyword in ["(주)스타티오", "이지영", "2,800,000", "임금명세표"]:
        assert keyword in normalized, f"missing keyword in PDF: {keyword}"
