from __future__ import annotations

import re
from pathlib import Path

_SAMPLES_DIR = Path("seed/samples")


def test_sample_1_normal_narrative() -> None:
    html = (_SAMPLES_DIR / "sample-1-normal.html").read_text(encoding="utf-8")
    assert re.search(r"총\s*\d+\s*조항", html)
    assert "위반 0" in html
    assert "부합" in html


def test_sample_2_warn_narrative() -> None:
    html = (_SAMPLES_DIR / "sample-2-warn.html").read_text(encoding="utf-8")
    warn_count = len(re.findall(r"주의|amber", html, flags=re.IGNORECASE))
    assert warn_count >= 1


def test_sample_3_violation_has_penalty_predetermined() -> None:
    html = (_SAMPLES_DIR / "sample-3-violation.html").read_text(encoding="utf-8")
    assert "위약" in html
    assert re.search(r"red|위반", html, flags=re.IGNORECASE)


def test_all_samples_have_summary_section() -> None:
    for name in ["sample-1-normal", "sample-2-warn", "sample-3-violation"]:
        html = (_SAMPLES_DIR / f"{name}.html").read_text(encoding="utf-8")
        assert "<html" in html.lower()
        assert re.search(r"summary|요약", html, flags=re.IGNORECASE)
