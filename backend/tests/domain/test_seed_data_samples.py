from __future__ import annotations

import re
from pathlib import Path

_SAMPLES_DIR = Path("seed/samples")


def test_sample_1_normal_narrative() -> None:
    html = (_SAMPLES_DIR / "sample-1-normal.html").read_text(encoding="utf-8")
    assert "근로계약서" in html
    assert "주식회사 테크스타트" in html
    assert "김민수" in html
    assert "통상임금" in html


def test_sample_2_warn_narrative() -> None:
    html = (_SAMPLES_DIR / "sample-2-warn.html").read_text(encoding="utf-8")
    assert "카페 모닝브루" in html
    assert "박지영" in html
    # 단시간 근로 특성: 수습 70% / 주휴 모호 / 연차 별도 협의
    assert re.search(r"수습|주휴|연차", html)


def test_sample_3_violation_has_penalty_predetermined() -> None:
    html = (_SAMPLES_DIR / "sample-3-violation.html").read_text(encoding="utf-8")
    assert "위약" in html
    assert re.search(r"경업금지|위약금", html)
    assert "이도현" in html


def test_all_samples_have_html_structure() -> None:
    for name in ["sample-1-normal", "sample-2-warn", "sample-3-violation"]:
        html = (_SAMPLES_DIR / f"{name}.html").read_text(encoding="utf-8")
        assert "<html" in html.lower()
        # 실제 근로계약서 본문 (제N조 구조)
        assert re.search(r"제\s*\d+\s*조", html)
