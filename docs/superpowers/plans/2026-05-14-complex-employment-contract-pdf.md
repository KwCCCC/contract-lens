# 복잡한 근로계약서 PDF 합성 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** L3 강도(도장 2 + 사인 2 + 손글씨 특약 3줄 + 표 침범 + 별지)의 회색지대 근로계약서 PDF 1건을 두 변형(A: Pillow 코드 / B: 외부 도구)으로 합성한다. 모든 산출물은 repo 루트의 `mock_contract/` 폴더에 self-contained 로 격리.

**Architecture:** Pillow 로 도장·사인 PNG 자산을 코드 자동 생성(A 변형) → Playwright 가 HTML/CSS 에 absolute 위치로 PNG overlay → A4 PDF 렌더. B 변형은 외부 무료 도구로 받은 PNG 를 같은 HTML 의 자산 경로 swap 으로 동일 절차로 렌더. Ground truth JSON 을 함께 commit 하여 후속 자동 채점의 base 로 활용. 의존성(Pillow)은 `backend/pyproject.toml` dev deps 에 추가하여 backend uv env 로 테스트 실행.

**Tech Stack:** Python 3.12, Pillow (신규), Playwright (기존 dev dep), pypdf (기존 dep), pytest (기존 dev dep), 한글 free 폰트 Gaegu (SIL OFL).

**Spec reference:** `docs/superpowers/specs/2026-05-14-complex-employment-contract-pdf-design.md`

---

## File Structure

| 경로 | 역할 | 생성/수정 |
| -- | -- | -- |
| `backend/pyproject.toml` | Pillow dev dep 추가 | 수정 |
| `mock_contract/scripts/gen_stamps.py` | Pillow 도장·사인 PNG 생성기 (A 변형 자산) | 신규 |
| `mock_contract/scripts/render_sample4.py` | Playwright HTML→PDF 렌더러 (A·B 변형 출력) | 신규 |
| `mock_contract/sample-4-complex.html` | HTML 소스 | 신규 |
| `mock_contract/sample-4-complex.gt.json` | 정답지 JSON | 신규 |
| `mock_contract/fonts/Gaegu-Regular.ttf` | 한글 손글씨 폰트 | 신규 |
| `mock_contract/fonts/OFL-Gaegu.txt` | 폰트 라이선스 | 신규 |
| `mock_contract/sources/stamps/A/{company,ceo,ceo-table}.png` | A 변형 도장 (자동 생성) | 신규 |
| `mock_contract/sources/signatures/A/{ceo,employee}.png` | A 변형 사인 (자동 생성) | 신규 |
| `mock_contract/sources/stamps/B/{company,ceo,ceo-table}.png` | B 변형 도장 (외부 다운) | 신규 |
| `mock_contract/sources/signatures/B/{ceo,employee}.png` | B 변형 사인 (외부 다운) | 신규 |
| `mock_contract/sample-4-complex-A.pdf` | A 변형 PDF | 신규 |
| `mock_contract/sample-4-complex-B.pdf` | B 변형 PDF | 신규 |
| `mock_contract/tests/conftest.py` | sys.path 조작 (scripts/ import) | 신규 |
| `mock_contract/tests/test_gen_stamps.py` | gen_stamps 단위 테스트 | 신규 |
| `mock_contract/tests/test_sample4_html.py` | HTML 콘텐츠 검증 | 신규 |
| `mock_contract/tests/test_sample4_pdf.py` | PDF 렌더 결과 검증 | 신규 |
| `mock_contract/tests/test_sample4_gt.py` | gt.json 스키마/일관성 검증 | 신규 |
| `mock_contract/README.md` | 폴더 설명 + 사용법 + A/B 비교 메모 | 신규 |
| `backend/seed/README.md` | mock_contract/ 외부 참조 한 줄 추가 | 수정 |

각 파일 책임 분리:
- `gen_stamps.py` 는 PNG 생성만, HTML/PDF 무관
- `render_sample4.py` 는 HTML→PDF 변환과 A/B 자산 swap 만, 콘텐츠 무관
- HTML 은 콘텐츠+레이아웃, 자산은 상대 경로 (`./sources/stamps/A/...`)
- gt.json 은 정답지 — 후속 자동 채점의 SSOT

테스트는 `mock_contract/tests/conftest.py` 에서 sys.path 에 `mock_contract/scripts/` 를 추가하여 `from gen_stamps import generate_stamp` 식으로 import. 모듈 패키지화하지 않는다.

테스트 실행:

```bash
cd backend && uv run pytest ../mock_contract/tests/ -v
```

CLI 실행:

```bash
cd backend && uv run python ../mock_contract/scripts/gen_stamps.py
cd backend && uv run python ../mock_contract/scripts/render_sample4.py --variant A
```

---

## Task 1: Pillow 의존성 추가 + 도장 PNG 생성 함수 (TDD)

**Files:**
- Modify: `backend/pyproject.toml` (dev deps)
- Create: `mock_contract/scripts/gen_stamps.py`
- Create: `mock_contract/tests/conftest.py`
- Create: `mock_contract/tests/test_gen_stamps.py`
- Create: `mock_contract/fonts/Gaegu-Regular.ttf`, `OFL-Gaegu.txt`

- [ ] **Step 1: Pillow dev dep 추가**

`backend/pyproject.toml` 의 `[dependency-groups]` `dev` 리스트에 다음 한 줄 추가 (기존 `playwright>=1.59.0,` 다음 줄):

```toml
  "Pillow>=11.0",
```

설치:

```bash
cd backend && uv sync --dev
```

기대: `Resolved ... packages` 출력, 에러 없음.

- [ ] **Step 2: conftest.py 작성 (sys.path 조작)**

Create `mock_contract/tests/conftest.py`:

```python
"""mock_contract/tests/ 가 mock_contract/scripts/ 의 모듈을 직접 import 할 수 있도록 sys.path 에 추가."""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
```

- [ ] **Step 3: 실패 테스트 작성**

Create `mock_contract/tests/test_gen_stamps.py`:

```python
"""gen_stamps.py — Pillow 도장/사인 PNG 생성기 단위 테스트."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from gen_stamps import generate_stamp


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
```

- [ ] **Step 4: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_gen_stamps.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'gen_stamps'`.

- [ ] **Step 5: 폰트 파일 다운로드**

```bash
mkdir -p mock_contract/fonts
curl -L -o mock_contract/fonts/Gaegu-Regular.ttf \
  https://github.com/google/fonts/raw/main/ofl/gaegu/Gaegu-Regular.ttf
curl -L -o mock_contract/fonts/OFL-Gaegu.txt \
  https://github.com/google/fonts/raw/main/ofl/gaegu/OFL.txt
ls -la mock_contract/fonts/
```

기대: ttf ~200KB, txt ~4KB.

- [ ] **Step 6: 최소 구현 작성**

Create `mock_contract/scripts/gen_stamps.py`:

```python
"""Pillow 로 한국 도장/사인 PNG 자산을 코드 자동 생성."""
from __future__ import annotations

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
```

- [ ] **Step 7: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_gen_stamps.py -v`
Expected: 2 PASS.

- [ ] **Step 8: Commit**

```bash
git add backend/pyproject.toml backend/uv.lock \
  mock_contract/scripts/gen_stamps.py \
  mock_contract/tests/conftest.py \
  mock_contract/tests/test_gen_stamps.py \
  mock_contract/fonts/Gaegu-Regular.ttf \
  mock_contract/fonts/OFL-Gaegu.txt
git commit -m "feat(mock_contract): gen_stamps 도장 PNG 생성 + Gaegu 폰트 + Pillow dep"
```

---

## Task 2: 사인 PNG 생성 함수 추가

**Files:**
- Modify: `mock_contract/scripts/gen_stamps.py`
- Modify: `mock_contract/tests/test_gen_stamps.py`

- [ ] **Step 1: 실패 테스트 추가**

`mock_contract/tests/test_gen_stamps.py` 끝에 추가:

```python
from gen_stamps import generate_signature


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
```

- [ ] **Step 2: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_gen_stamps.py::test_generate_signature_creates_transparent_png -v`
Expected: FAIL with `ImportError: cannot import name 'generate_signature'`.

- [ ] **Step 3: generate_signature 구현 추가**

`mock_contract/scripts/gen_stamps.py` 끝에 추가:

```python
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
```

- [ ] **Step 4: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_gen_stamps.py -v`
Expected: 4 PASS.

- [ ] **Step 5: Commit**

```bash
git add mock_contract/scripts/gen_stamps.py mock_contract/tests/test_gen_stamps.py
git commit -m "feat(mock_contract): gen_stamps 사인 PNG 생성 함수 추가"
```

---

## Task 3: gen_stamps.py CLI + A 변형 자산 일괄 생성

**Files:**
- Modify: `mock_contract/scripts/gen_stamps.py`
- Modify: `mock_contract/tests/test_gen_stamps.py`
- Create: `mock_contract/sources/stamps/A/{company,ceo,ceo-table}.png`
- Create: `mock_contract/sources/signatures/A/{ceo,employee}.png`

- [ ] **Step 1: 실패 테스트 추가**

`mock_contract/tests/test_gen_stamps.py` 끝에 추가:

```python
import subprocess
import sys


def test_cli_generates_all_assets(tmp_path: Path) -> None:
    script = Path(__file__).resolve().parents[1] / "scripts" / "gen_stamps.py"
    result = subprocess.run(
        [sys.executable, str(script), "--out-root", str(tmp_path / "out")],
        capture_output=True,
        text=True,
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
```

- [ ] **Step 2: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_gen_stamps.py::test_cli_generates_all_assets -v`
Expected: FAIL — CLI entrypoint 미구현.

- [ ] **Step 3: CLI main 추가**

`mock_contract/scripts/gen_stamps.py` 끝에 추가:

```python
import argparse


def _generate_a_variant(out_root: Path) -> None:
    stamps_dir = out_root / "stamps" / "A"
    sigs_dir = out_root / "signatures" / "A"
    generate_stamp("(주)스타티오", stamps_dir / "company.png", size=180)
    generate_stamp("김민수", stamps_dir / "ceo.png", size=140)
    generate_stamp("김민수", stamps_dir / "ceo-table.png", size=120)
    generate_signature("김민수", sigs_dir / "ceo.png", width=240, height=70)
    generate_signature("이지영", sigs_dir / "employee.png", width=240, height=70)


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
    print(f"OK 5 PNG generated under {args.out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_gen_stamps.py -v`
Expected: 5 PASS.

- [ ] **Step 5: 실제 자산 생성 (default 경로)**

```bash
cd backend && uv run python ../mock_contract/scripts/gen_stamps.py
ls ../mock_contract/sources/stamps/A/
ls ../mock_contract/sources/signatures/A/
```

기대: 각 디렉토리에 명시된 PNG 파일 존재.

- [ ] **Step 6: Commit (코드 + 자산)**

```bash
git add mock_contract/scripts/gen_stamps.py \
  mock_contract/tests/test_gen_stamps.py \
  mock_contract/sources/stamps/A/ \
  mock_contract/sources/signatures/A/
git commit -m "feat(mock_contract): gen_stamps CLI + A 변형 PNG 5개 생성"
```

---

## Task 4: HTML 골격 작성 (본문 콘텐츠 + 별지)

**Files:**
- Create: `mock_contract/sample-4-complex.html`
- Create: `mock_contract/tests/test_sample4_html.py`

- [ ] **Step 1: 실패 테스트 작성**

Create `mock_contract/tests/test_sample4_html.py`:

```python
"""sample-4-complex.html 콘텐츠 검증."""
from __future__ import annotations

from pathlib import Path

HTML_PATH = Path(__file__).resolve().parents[1] / "sample-4-complex.html"


def _html() -> str:
    return HTML_PATH.read_text(encoding="utf-8")


def test_html_exists() -> None:
    assert HTML_PATH.exists()


def test_html_contains_dummy_fields() -> None:
    h = _html()
    for keyword in [
        "(주)스타티오",
        "김민수",
        "이지영",
        "마케팅 콘텐츠 매니저",
        "2,800,000",
        "09:00",
        "18:00",
        "서울특별시 강남구",
        "2026-06-01",
        "2027-05-31",
    ]:
        assert keyword in h, f"missing keyword: {keyword}"


def test_html_contains_payroll_table_on_page2() -> None:
    h = _html()
    assert "임금명세표" in h
    assert "page-break" in h or "page-break-before" in h
    for item in ["기본급", "식대", "교통비", "국민연금", "건강보험", "소득세", "실수령"]:
        assert item in h, f"missing payroll item: {item}"
```

- [ ] **Step 2: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_sample4_html.py -v`
Expected: FAIL — HTML 파일 없음.

- [ ] **Step 3: HTML 작성 (본문 + 별지, 도장/사인 overlay 는 다음 Task)**

Create `mock_contract/sample-4-complex.html`:

```html
<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <title>근로계약서 - (주)스타티오 마케팅 콘텐츠 매니저</title>
  <style>
    @font-face {
      font-family: "Gaegu";
      src: url("./fonts/Gaegu-Regular.ttf") format("truetype");
    }
    body { font-family: "Nanum Gothic", "Apple SD Gothic Neo", sans-serif; font-size: 12pt; line-height: 1.6; margin: 40px; }
    h1.title { text-align: center; font-size: 22pt; margin-bottom: 24px; }
    h2.article { font-size: 14pt; margin-top: 18px; margin-bottom: 6px; }
    table { border-collapse: collapse; margin: 8px 0; width: 100%; }
    th, td { border: 1px solid #333; padding: 6px 10px; text-align: left; }
    ol { padding-left: 24px; }
    p { margin: 4px 0; }
    .signature-block { position: relative; margin-top: 32px; }
    .handwritten { font-family: "Gaegu", cursive; font-size: 13pt; color: #222; }
    .page-break { page-break-before: always; }
    .payroll th, .payroll td { text-align: right; }
    .payroll th:first-child, .payroll td:first-child { text-align: left; }
  </style>
</head>
<body>
  <h1 class="title">근로계약서</h1>
  <p>사용자 (주)스타티오 (이하 "갑")와(과) 근로자 이지영 (이하 "을")는 아래와 같이 근로계약을 체결한다.</p>

  <h2 class="article">제1조 (근로계약기간)</h2>
  <p>근로계약기간은 2026-06-01 부터 2027-05-31 까지로 한다.</p>

  <h2 class="article">제2조 (근무장소)</h2>
  <p>서울특별시 강남구 (갑의 본사). 갑은 업무상 필요에 따라 사전 협의 후 근무장소를 변경할 수 있다.</p>

  <h2 class="article">제3조 (업무의 내용)</h2>
  <p>을은 갑의 마케팅팀 소속으로 마케팅 콘텐츠 매니저 업무를 수행한다.</p>

  <h2 class="article">제4조 (소정근로시간 및 휴게시간)</h2>
  <ol>
    <li>소정근로시간은 09:00 부터 18:00 까지로 하며, 1일 8시간으로 한다.</li>
    <li>휴게시간은 12:00 부터 13:00 까지 60분으로 하며, 근로시간에 산입하지 아니한다.</li>
  </ol>

  <h2 class="article">제5조 (임금)</h2>
  <table>
    <tr><th>구분</th><th>내용</th></tr>
    <tr><td>월 보수</td><td>2,800,000 원</td></tr>
    <tr><td>지급일</td><td>매월 25일 (휴일인 경우 직전 영업일)</td></tr>
    <tr><td>지급방법</td><td>을이 지정한 계좌로 입금한다.</td></tr>
  </table>

  <h2 class="article">제6조 (연장·야간·휴일근로 가산수당)</h2>
  <p>법정 근로시간을 초과하는 연장근로, 22:00 이후의 야간근로, 휴일근로에 대하여는 통상임금의 100분의 50 이상을 가산하여 지급한다.</p>

  <h2 class="article">제7조 (연차유급휴가)</h2>
  <p>연차유급휴가는 근로기준법 제60조에서 정한 바에 따라 부여한다.</p>

  <h2 class="article">제8조 (4대 사회보험)</h2>
  <p>갑은 국민연금·건강보험·고용보험·산재보험에 가입하고 사용자 부담분을 부담한다.</p>

  <h2 class="article">제9조 (퇴직금)</h2>
  <p>갑은 을이 계속근로기간 1년 이상인 경우 근로자퇴직급여 보장법에 따라 평균임금 30일분에 근속연수를 곱한 퇴직금을 지급한다.</p>

  <h2 class="article">제10조 (해고 및 해고예고)</h2>
  <p>갑이 을을 해고하고자 할 경우에는 정당한 사유가 있어야 하며, 해고일 30일 전에 예고하거나 30일분 이상의 통상임금을 해고예고수당으로 지급한다.</p>

  <h2 class="article">제11조 (비밀유지 및 일반의무)</h2>
  <p>을은 재직 중 업무상 알게 된 갑의 영업비밀을 외부에 누설하지 아니한다.</p>

  <p style="margin-top: 32px;">위 계약을 증명하기 위하여 본 계약서를 2부 작성하여 갑과 을이 서명·날인 후 각 1부씩 보관한다.</p>
  <p style="margin-top: 24px;">2026-05-31</p>

  <table class="signature-block" style="margin-top: 8px; position: relative;">
    <tr><td style="width:30%;">사용자(갑)</td><td>(주)스타티오 대표이사 김민수 (인)</td></tr>
    <tr><td>근로자(을)</td><td>이지영 (인)</td></tr>
  </table>

  <div class="page-break"></div>

  <h1 class="title">별지 — 임금명세표</h1>
  <p>계약일자: 2026-05-31 / 근로자: 이지영 / 회사: (주)스타티오</p>
  <table class="payroll">
    <tr><th>항목</th><th>금액 (원)</th></tr>
    <tr><td>기본급</td><td>2,800,000</td></tr>
    <tr><td>식대</td><td>100,000</td></tr>
    <tr><td>교통비</td><td>50,000</td></tr>
    <tr><td>국민연금</td><td>-126,000</td></tr>
    <tr><td>건강보험</td><td>-99,000</td></tr>
    <tr><td>소득세</td><td>-30,000</td></tr>
    <tr><td><strong>실수령</strong></td><td><strong>2,695,000</strong></td></tr>
  </table>
</body>
</html>
```

- [ ] **Step 4: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_sample4_html.py -v`
Expected: 3 PASS.

- [ ] **Step 5: Commit**

```bash
git add mock_contract/sample-4-complex.html mock_contract/tests/test_sample4_html.py
git commit -m "feat(mock_contract): HTML 골격 (본문 11조항 + 별지 임금명세표)"
```

---

## Task 5: HTML 에 도장/사인/손글씨 특약 overlay 추가

**Files:**
- Modify: `mock_contract/sample-4-complex.html`
- Modify: `mock_contract/tests/test_sample4_html.py`

- [ ] **Step 1: 실패 테스트 추가**

`mock_contract/tests/test_sample4_html.py` 끝에 추가:

```python
def test_html_has_stamp_and_signature_overlays() -> None:
    h = _html()
    assert h.count('data-asset="stamp-company"') >= 1
    assert h.count('data-asset="stamp-ceo"') >= 1
    assert h.count('data-asset="stamp-ceo-table"') >= 1
    assert h.count('data-asset="signature-ceo"') >= 1
    assert h.count('data-asset="signature-employee"') >= 1


def test_html_has_handwritten_clauses() -> None:
    h = _html()
    for clause in [
        "수습기간 6개월",
        "수습 중 임금 80%",
        "야간/주말 근무 시 추가수당은 별도 협의",
        "퇴사 시 30일 전 서면 통보",
    ]:
        assert clause in h, f"missing handwritten clause: {clause}"
    assert "handwritten" in h


def test_html_has_rotation_and_overlap_styles() -> None:
    h = _html()
    assert "transform: rotate" in h or "transform:rotate" in h
    assert "position: absolute" in h or "position:absolute" in h
```

- [ ] **Step 2: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_sample4_html.py -v`
Expected: 3 PASS (Task 4 의 것), 3 FAIL (새 테스트).

- [ ] **Step 3: HTML 에 overlay + 손글씨 특약 추가**

기존 `<style>` 안에 다음 CSS rule 추가 (마지막 `}` 바로 앞):

```css
    .stamp { position: absolute; opacity: 0.85; filter: blur(0.5px); pointer-events: none; }
    .stamp-company { transform: rotate(5deg); width: 120px; right: 60px; top: -20px; }
    .stamp-ceo { transform: rotate(-3deg); width: 90px; right: 90px; top: 10px; }
    .stamp-ceo-table { transform: rotate(2deg); width: 80px; right: 0; top: 0; }
    .sig { position: absolute; pointer-events: none; }
    .sig-ceo { width: 140px; right: 200px; top: 5px; }
    .sig-employee { width: 140px; right: 200px; top: 50px; }
    .handwritten-margin { position: absolute; right: 0; transform: rotate(-2deg); }
    .payroll-cell { position: relative; }
```

기존 서명 표를 다음으로 교체:

```html
  <table class="signature-block" style="margin-top: 8px; position: relative;">
    <tr>
      <td style="width:30%;">사용자(갑)</td>
      <td style="position: relative; height: 90px;">
        (주)스타티오 대표이사 김민수 (인)
        <img class="stamp stamp-company" src="./sources/stamps/A/company.png" data-asset="stamp-company" alt="회사직인">
        <img class="stamp stamp-ceo" src="./sources/stamps/A/ceo.png" data-asset="stamp-ceo" alt="대표인장">
        <img class="sig sig-ceo" src="./sources/signatures/A/ceo.png" data-asset="signature-ceo" alt="대표사인">
      </td>
    </tr>
    <tr>
      <td>근로자(을)</td>
      <td style="position: relative; height: 70px;">
        이지영 (인)
        <img class="sig sig-employee" src="./sources/signatures/A/employee.png" data-asset="signature-employee" alt="근로자사인">
      </td>
    </tr>
  </table>
```

손글씨 특약 추가. 제5조 (임금) 표 바로 다음에:

```html
  <div style="position: relative; height: 0;">
    <div class="handwritten handwritten-margin" style="top: -180px; right: 10px; max-width: 280px;">
      ※ 수습기간 6개월, 수습 중 임금 80%
    </div>
  </div>
```

제6조 (가산수당) 다음에:

```html
  <div style="position: relative; height: 0;">
    <div class="handwritten handwritten-margin" style="top: -50px; right: 10px; max-width: 320px;">
      ※ 야간/주말 근무 시 추가수당은 별도 협의
    </div>
  </div>
```

제10조 (해고) 다음에:

```html
  <div style="position: relative; height: 0;">
    <div class="handwritten handwritten-margin" style="top: -50px; right: 10px; max-width: 280px;">
      ※ 퇴사 시 30일 전 서면 통보
    </div>
  </div>
```

별지 임금명세표의 `<strong>실수령</strong>` 행 td 에 `class="payroll-cell"` 추가하고 셀 안에 도장 침범 `<img>` 추가:

```html
    <tr>
      <td><strong>실수령</strong></td>
      <td class="payroll-cell">
        <strong>2,695,000</strong>
        <img class="stamp stamp-ceo-table" src="./sources/stamps/A/ceo-table.png" data-asset="stamp-ceo-table" alt="대표인장-표침범" style="position: absolute;">
      </td>
    </tr>
```

- [ ] **Step 4: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_sample4_html.py -v`
Expected: 6 PASS.

- [ ] **Step 5: Commit**

```bash
git add mock_contract/sample-4-complex.html mock_contract/tests/test_sample4_html.py
git commit -m "feat(mock_contract): HTML 도장/사인 overlay + 손글씨 특약 3줄 + 표 셀 침범"
```

---

## Task 6: render_sample4.py — Playwright 로 A/B 변형 PDF 렌더

**Files:**
- Create: `mock_contract/scripts/render_sample4.py`
- Create: `mock_contract/tests/test_sample4_pdf.py`

- [ ] **Step 1: 실패 테스트 작성**

Create `mock_contract/tests/test_sample4_pdf.py`:

```python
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
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("variant", ["A"])
def test_render_produces_two_page_pdf(variant: str) -> None:
    _run_render(variant)
    pdf_path = MOCK_DIR / f"sample-4-complex-{variant}.pdf"
    assert pdf_path.exists()
    reader = PdfReader(str(pdf_path))
    assert len(reader.pages) == 2


@pytest.mark.parametrize("variant", ["A"])
def test_render_pdf_contains_dummy_text(variant: str) -> None:
    _run_render(variant)
    pdf_path = MOCK_DIR / f"sample-4-complex-{variant}.pdf"
    reader = PdfReader(str(pdf_path))
    full_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    normalized = "".join(full_text.split())
    for keyword in ["(주)스타티오", "이지영", "2,800,000", "임금명세표"]:
        assert keyword in normalized, f"missing keyword in PDF: {keyword}"
```

B 변형 테스트는 외부 자산이 commit 된 후 (Task 7) 활성화되므로 Task 6 단계에선 A 만 parametrize.

Chromium PDF 의 한국어 텍스트 추출 시 일부 문자 사이에 공백이 삽입되는 known issue 가 있어, `extract_text()` 결과의 모든 whitespace 를 제거한 `normalized` 문자열에 대해 substring 매치한다. spec §6 의 ground truth 원본 키워드 ("(주)스타티오") 는 그대로 유지.

- [ ] **Step 2: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_sample4_pdf.py -v`
Expected: FAIL — render_sample4 미존재.

- [ ] **Step 3: render_sample4.py 작성**

Create `mock_contract/scripts/render_sample4.py`:

```python
"""Playwright 로 mock_contract/sample-4-complex.html 을 A/B 변형 PDF 로 렌더.

variant 별로 도장/사인 자산 폴더를 swap 한 임시 HTML 을 만든 후 PDF 출력.
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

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
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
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
```

- [ ] **Step 4: Playwright Chromium 설치 확인**

```bash
cd backend && uv run playwright install chromium
```

기대: chromium 다운로드 또는 "already installed" 메시지.

- [ ] **Step 5: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_sample4_pdf.py -v`
Expected: 2 PASS.

- [ ] **Step 6: PDF 산출물 확인**

```bash
ls -la mock_contract/sample-4-complex-A.pdf
```

기대: 수십~수백 KB PDF 파일.

- [ ] **Step 7: Commit**

```bash
git add mock_contract/scripts/render_sample4.py \
  mock_contract/tests/test_sample4_pdf.py \
  mock_contract/sample-4-complex-A.pdf
git commit -m "feat(mock_contract): render_sample4 Playwright + A 변형 PDF 출력"
```

---

## Task 7: B 변형 외부 자산 다운로드 + B 변형 PDF 렌더

**Files:**
- Create: `mock_contract/sources/stamps/B/{company,ceo,ceo-table}.png` (외부 다운, 사용자 작업)
- Create: `mock_contract/sources/signatures/B/{ceo,employee}.png` (외부 다운)
- Modify: `mock_contract/tests/test_sample4_pdf.py` — B variant 활성화

- [ ] **Step 1: 외부 도구로 자산 다운로드 (사용자 작업)**

다음 5개 PNG 를 외부 무료 도구로 만들어 지정 경로에 저장:

| 경로 | 도구 | 입력 |
| -- | -- | -- |
| `mock_contract/sources/stamps/B/company.png` | stampng.com | 회사명 "(주)스타티오" 원형 도장 |
| `mock_contract/sources/stamps/B/ceo.png` | stampng.com | 대표명 "김민수" 원형 도장 |
| `mock_contract/sources/stamps/B/ceo-table.png` | stampng.com | 대표명 "김민수" 작은 도장 (별지 표 셀 침범용) |
| `mock_contract/sources/signatures/B/ceo.png` | signature.com 또는 손글씨 사인 생성기 | "김민수" 사인 |
| `mock_contract/sources/signatures/B/employee.png` | 같은 도구 | "이지영" 사인 |

각 PNG 는 투명 배경 권장. 사용 도구 약관 확인 (stampng.com 은 개인 사용 free, 상업/발표 사용 시 약관 재확인).

- [ ] **Step 2: 자산 5개 모두 존재 확인**

```bash
ls -la mock_contract/sources/stamps/B/
ls -la mock_contract/sources/signatures/B/
```

기대: 5개 PNG 파일.

- [ ] **Step 3: 테스트 활성화**

`mock_contract/tests/test_sample4_pdf.py` 의 두 `parametrize` 데코레이터를 `["A"]` 에서 `["A", "B"]` 로 변경:

```python
@pytest.mark.parametrize("variant", ["A", "B"])
def test_render_produces_two_page_pdf(variant: str) -> None:
    ...

@pytest.mark.parametrize("variant", ["A", "B"])
def test_render_pdf_contains_dummy_text(variant: str) -> None:
    ...  # 본문 normalized substring 매치 (Task 6 §Step 1 그대로)
```

- [ ] **Step 4: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_sample4_pdf.py -v`
Expected: 4 PASS.

- [ ] **Step 5: B 변형 PDF 시각 확인**

```bash
ls -la mock_contract/sample-4-complex-B.pdf
```

PDF viewer 로 열어 도장/사인이 실제로 들어갔는지 시각 확인. 사용자가 PDF 검토 후 OK.

- [ ] **Step 6: Commit (자산 + PDF + test 활성화)**

```bash
git add mock_contract/sources/stamps/B/ \
  mock_contract/sources/signatures/B/ \
  mock_contract/sample-4-complex-B.pdf \
  mock_contract/tests/test_sample4_pdf.py
git commit -m "feat(mock_contract): B 변형 외부 자산 + B PDF 렌더"
```

---

## Task 8: Ground truth JSON 작성

**Files:**
- Create: `mock_contract/sample-4-complex.gt.json`
- Create: `mock_contract/tests/test_sample4_gt.py`

- [ ] **Step 1: 실패 테스트 작성**

Create `mock_contract/tests/test_sample4_gt.py`:

```python
"""sample-4-complex.gt.json 스키마 / 일관성 검증."""
from __future__ import annotations

import json
from pathlib import Path

MOCK_DIR = Path(__file__).resolve().parents[1]
GT_PATH = MOCK_DIR / "sample-4-complex.gt.json"
HTML_PATH = MOCK_DIR / "sample-4-complex.html"


def _gt() -> dict:
    return json.loads(GT_PATH.read_text(encoding="utf-8"))


def test_gt_exists() -> None:
    assert GT_PATH.exists()


def test_gt_required_top_fields() -> None:
    gt = _gt()
    for key in ("sample_id", "difficulty", "scenario", "pages", "fields", "handwritten_clauses", "stamps", "signatures", "tables"):
        assert key in gt, f"missing top key: {key}"
    assert gt["sample_id"] == "sample-4-complex"
    assert gt["difficulty"] == "L3"
    assert gt["pages"] == 2


def test_gt_fields_match_html() -> None:
    gt = _gt()
    html = HTML_PATH.read_text(encoding="utf-8")
    f = gt["fields"]
    assert f["company_name"] in html
    assert f["ceo_name"] in html
    assert f["employee_name"] in html
    assert f"{f['monthly_wage']:,}" in html


def test_gt_stamp_and_signature_counts() -> None:
    gt = _gt()
    assert len(gt["stamps"]) == 3
    assert sum(1 for s in gt["stamps"] if s["overlaps_table"]) == 2
    assert len(gt["signatures"]) == 2


def test_gt_handwritten_clauses_in_html() -> None:
    gt = _gt()
    html = HTML_PATH.read_text(encoding="utf-8")
    assert len(gt["handwritten_clauses"]) == 3
    for clause in gt["handwritten_clauses"]:
        assert clause in html, f"handwritten clause missing in HTML: {clause}"


def test_gt_payroll_table_sum_consistency() -> None:
    gt = _gt()
    payroll = gt["tables"][0]["rows"]
    items = {r["항목"]: r["금액"] for r in payroll}
    expected_total = items["기본급"] + items["식대"] + items["교통비"] + items["국민연금"] + items["건강보험"] + items["소득세"]
    assert items["실수령"] == expected_total, f"payroll sum mismatch: expected {expected_total}, got {items['실수령']}"
```

- [ ] **Step 2: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_sample4_gt.py -v`
Expected: FAIL — gt.json 미존재.

- [ ] **Step 3: gt.json 작성**

Create `mock_contract/sample-4-complex.gt.json`:

```json
{
  "sample_id": "sample-4-complex",
  "difficulty": "L3",
  "scenario": "회색지대",
  "pages": 2,
  "fields": {
    "company_name": "(주)스타티오",
    "ceo_name": "김민수",
    "employee_name": "이지영",
    "job_title": "마케팅 콘텐츠 매니저",
    "monthly_wage": 2800000,
    "work_hours": "09:00-18:00",
    "break_minutes": 60,
    "workplace": "서울특별시 강남구",
    "contract_start": "2026-06-01",
    "contract_end": "2027-05-31"
  },
  "handwritten_clauses": [
    "수습기간 6개월, 수습 중 임금 80%",
    "야간/주말 근무 시 추가수당은 별도 협의",
    "퇴사 시 30일 전 서면 통보"
  ],
  "stamps": [
    {"type": "회사직인", "page": 1, "label": "(주)스타티오", "position": "대표 서명란 옆", "overlaps_table": true},
    {"type": "대표인장", "page": 1, "label": "김민수", "position": "대표 서명란 위", "overlaps_table": false},
    {"type": "대표인장", "page": 2, "label": "김민수", "position": "임금명세표 우하단 셀", "overlaps_table": true}
  ],
  "signatures": [
    {"signer": "대표 김민수", "page": 1},
    {"signer": "근로자 이지영", "page": 1}
  ],
  "tables": [
    {
      "page": 2,
      "title": "임금명세표",
      "rows": [
        {"항목": "기본급", "금액": 2800000},
        {"항목": "식대", "금액": 100000},
        {"항목": "교통비", "금액": 50000},
        {"항목": "국민연금", "금액": -126000},
        {"항목": "건강보험", "금액": -99000},
        {"항목": "소득세", "금액": -30000},
        {"항목": "실수령", "금액": 2695000}
      ]
    }
  ]
}
```

- [ ] **Step 4: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest ../mock_contract/tests/test_sample4_gt.py -v`
Expected: 6 PASS.

- [ ] **Step 5: Commit**

```bash
git add mock_contract/sample-4-complex.gt.json mock_contract/tests/test_sample4_gt.py
git commit -m "feat(mock_contract): ground truth JSON + 스키마/HTML 일관성 검증"
```

---

## Task 9: README 작성 (mock_contract/README.md + backend 외부 참조)

**Files:**
- Create: `mock_contract/README.md`
- Modify: `backend/seed/README.md`

- [ ] **Step 1: mock_contract/README.md 작성**

Create `mock_contract/README.md`:

```markdown
# mock_contract — Upstage vs ChatGPT 벤치마크용 합성 근로계약서

복잡한 한국어 근로계약서 PDF 1건 (도장 2 + 사인 2 + 손글씨 특약 3줄 + 표 침범 + 별지) 의 합성 자료. Upstage Document Parse + Information Extract API 와 OpenAI ChatGPT API 의 한국어 OCR/추출 성능 차이를 측정하기 위한 입력.

기존 `backend/seed/sample-1~3` 와 별개. 본 폴더는 self-contained.

## 산출물 구조

| 경로 | 내용 |
| -- | -- |
| `sample-4-complex.html` | HTML 소스 (Playwright 입력) |
| `sample-4-complex-A.pdf` | A 변형 PDF (Pillow 코드로 만든 도장/사인) |
| `sample-4-complex-B.pdf` | B 변형 PDF (외부 도구로 만든 도장/사인) |
| `sample-4-complex.gt.json` | 정답지 (후속 자동 채점 base) |
| `fonts/Gaegu-Regular.ttf` | 한글 손글씨 폰트 (SIL OFL) |
| `fonts/OFL-Gaegu.txt` | 폰트 라이선스 |
| `sources/stamps/A/{company,ceo,ceo-table}.png` | A 변형 도장 (Pillow 자동 생성) |
| `sources/signatures/A/{ceo,employee}.png` | A 변형 사인 (Pillow 자동 생성) |
| `sources/stamps/B/{company,ceo,ceo-table}.png` | B 변형 도장 (외부 도구 다운) |
| `sources/signatures/B/{ceo,employee}.png` | B 변형 사인 (외부 도구 다운) |
| `scripts/gen_stamps.py` | A 변형 자산 생성기 (Pillow) |
| `scripts/render_sample4.py` | Playwright HTML→PDF 렌더 (A/B) |
| `tests/` | pytest 단위 테스트 |

## 사용법

의존성은 `backend/pyproject.toml` 의 dev deps 사용 (Pillow, Playwright, pypdf, pytest).

A 변형 자산 재생성:

```bash
cd backend && uv run python ../mock_contract/scripts/gen_stamps.py
```

A 변형 PDF 재렌더:

```bash
cd backend && uv run python ../mock_contract/scripts/render_sample4.py --variant A
```

B 변형 PDF 재렌더 (외부 자산 다운 후):

```bash
cd backend && uv run python ../mock_contract/scripts/render_sample4.py --variant B
```

테스트:

```bash
cd backend && uv run pytest ../mock_contract/tests/ -v
```

## A/B 두 변형 비교

A 와 B 의 차이는 도장/사인 PNG 의 *생성 방식* 만. HTML/CSS/콘텐츠는 동일.

| 변형 | 도장 출처 | 사인 출처 | 장점 | 단점 |
| -- | -- | -- | -- | -- |
| A | Pillow 코드 (`gen_stamps.py`) | Pillow + Gaegu 폰트 | reproducible, 라이선스 깨끗 | 사인이 정자체 손글씨 폰트라 약간 부자연 |
| B | stampng.com 등 외부 무료 도구 | signature.com 등 | 더 자연스러운 시각 | 외부 의존, 약관 확인 필요 |

발표 채택본 결정 시 본 README 의 본 절에 사유 메모 추가.

## L3 어려움 강도

- 도장 2개 (회사 직인 회전 5도 + 표 셀 침범 / 대표 인장 회전 -3도 + 사인과 겹침)
- 사인 2개 (대표 + 근로자, 도장과 일부 겹침)
- 손글씨 특약 3줄 (회색지대 — 수습 6개월, 야간수당 별도 협의, 30일 전 통보)
- 별지 임금명세표 (page 2) + 표 셀 도장 침범 1개

## 본 자료 외 보조

- spec: `docs/superpowers/specs/2026-05-14-complex-employment-contract-pdf-design.md`
- plan: `docs/superpowers/plans/2026-05-14-complex-employment-contract-pdf.md`
- 후속 spec (벤치마크 호출 코드 / 자동 채점 / 메트릭) 은 별도 작성 예정
```

- [ ] **Step 2: backend/seed/README.md 외부 참조 한 줄 추가**

`backend/seed/README.md` §10 (sample 계약서) 끝에 다음 줄 추가 (§10 마지막 줄 다음):

```markdown
sample-4 (도장·사인·손글씨 혼재 — Upstage vs ChatGPT 벤치마크용) 는 본 디렉토리와 별개로 `mock_contract/` 폴더에 self-contained 로 격리. 자세한 내용은 `mock_contract/README.md` 참조.
```

- [ ] **Step 3: Commit**

```bash
git add mock_contract/README.md backend/seed/README.md
git commit -m "docs(mock_contract): README + backend/seed/README 외부 참조"
```

---

## DoD (완료 기준 — Task 9 완료 후 일괄 검증)

- [ ] `cd backend && uv run pytest ../mock_contract/tests/ -v` 모두 PASS (gen_stamps 5 + html 6 + pdf 4 + gt 6 = 21 PASS)
- [ ] `mock_contract/sample-4-complex-A.pdf` 존재, 2 페이지, PDF viewer 시각 확인 (도장 2 + 사인 2 + 손글씨 특약 3 + 표 셀 도장 침범)
- [ ] `mock_contract/sample-4-complex-B.pdf` 존재, 2 페이지, 동일 시각 확인
- [ ] `mock_contract/sample-4-complex.gt.json` 모든 필드 채움
- [ ] `gen_stamps.py` 와 `render_sample4.py` 가 reproducible (동일 입력 → 동일 출력)
- [ ] Gaegu 폰트 OFL 라이선스 파일 commit (`mock_contract/fonts/OFL-Gaegu.txt`)
- [ ] B 변형 외부 도구 약관 확인 결과 메모 (`mock_contract/README.md` 또는 commit message)
- [ ] `mock_contract/README.md` 존재 + A/B 비교 채택본 결정 사유 기록 (PDF 비교 후)
- [ ] `backend/seed/README.md` 에 mock_contract/ 외부 참조 한 줄 추가
- [ ] `cd backend && uv run ruff check ../mock_contract/scripts/ && uv run mypy --strict ../mock_contract/scripts/gen_stamps.py ../mock_contract/scripts/render_sample4.py` 통과

---

## Self-Review

**1. Spec coverage:**
- §2 산출물 → Task 1~9 모두 cover (mock_contract/ 기반 경로로 갱신됨)
- §3 본문 콘텐츠 → Task 4 (HTML 골격) + Task 8 (gt.json) — 회색지대 특약 3줄도 매핑됨
- §4 L3 시각 효과 → Task 5 (도장/사인/손글씨 overlay) + Task 4 (별지 페이지 break) + Task 5 (표 셀 도장 침범)
- §5 도장/사인 PNG (A·B 두 방식) → Task 1~3 (A) + Task 7 (B)
- §6 ground truth 스키마 → Task 8
- §7 작업 순서 → Task 분해 순서 일치
- §8 DoD → Plan 의 DoD 섹션과 1:1 대응
- §9 Out of scope → 명시적으로 제외 (API 호출, 메트릭, samples.yaml/build_samples 통합 등)

**2. Placeholder scan:**
- TBD/TODO 없음
- "사용자 작업" 명시된 부분 (Task 7 외부 다운) 은 step 명시적으로 그렇게 표시

**3. Type consistency:**
- `generate_stamp(text, out_path, size, blur_radius, alpha)` 시그니처가 Task 1, 3 일치
- `generate_signature(name, out_path, width, height, font_size)` Task 2, 3 일치
- `render(variant)` Task 6 일치
- gt.json 키 이름이 Task 8 spec 과 §6 spec 동일
- HTML 의 `data-asset` 마커가 Task 5 의 5개 (stamp-company, stamp-ceo, stamp-ceo-table, signature-ceo, signature-employee) Task 5 spec 과 일치
- 자산 경로 (`sources/stamps/{A,B}/...`) 가 HTML img src 와 render_sample4.py 의 swap 패턴과 일치

검토 결과 issue 없음.

---

## 참고

- spec: `docs/superpowers/specs/2026-05-14-complex-employment-contract-pdf-design.md`
- 폰트 출처: [Gaegu — Google Fonts (SIL OFL)](https://fonts.google.com/specimen/Gaegu)
- 외부 도장 도구 후보: stampng.com, donue.co.kr
- 기존 backend sample-1~3 패턴 참조: `backend/seed/samples/sample-1-normal.html`
