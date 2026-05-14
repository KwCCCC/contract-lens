# 복잡한 근로계약서 PDF 합성 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** L3 강도(도장 2 + 사인 2 + 손글씨 특약 3줄 + 표 침범 + 별지)의 회색지대 근로계약서 PDF 1건을 두 변형(A: Pillow 코드 / B: 외부 도구)으로 합성한다.

**Architecture:** Pillow 로 도장·사인 PNG 자산을 코드 자동 생성(A 변형) → Playwright 가 HTML/CSS 에 absolute 위치로 PNG overlay → A4 PDF 렌더. B 변형은 외부 무료 도구로 받은 PNG 를 같은 HTML 에 swap 하여 동일 절차로 렌더. Ground truth JSON 을 함께 commit 하여 후속 자동 채점의 base 로 활용.

**Tech Stack:** Python 3.12, Pillow (신규), Playwright (기존 dev dep), pypdf (기존 dep), pytest (기존 dev dep), 한글 free 폰트 Gaegu (SIL OFL).

**Spec reference:** `docs/superpowers/specs/2026-05-14-complex-employment-contract-pdf-design.md`

---

## File Structure

| 경로 | 역할 | 생성/수정 |
| -- | -- | -- |
| `backend/pyproject.toml` | Pillow dev dep 추가 | 수정 |
| `backend/scripts/gen_stamps.py` | Pillow 도장·사인 PNG 생성기 (A 변형 자산) | 신규 |
| `backend/scripts/render_sample4.py` | Playwright HTML→PDF 렌더러 (A/B 변형 출력) | 신규 |
| `backend/seed/samples/sample-4-complex.html` | HTML 소스 (Playwright 입력) | 신규 |
| `backend/seed/samples/sample-4-complex.gt.json` | 정답지 JSON | 신규 |
| `backend/seed/samples/fonts/Gaegu-Regular.ttf` | 한글 손글씨 폰트 (SIL OFL) | 신규 |
| `backend/seed/samples/sources/stamps/sample-4/A/{company,ceo,ceo-table}.png` | A 변형 도장 PNG | 신규 (자동 생성) |
| `backend/seed/samples/sources/signatures/sample-4/A/{ceo,employee}.png` | A 변형 사인 PNG | 신규 (자동 생성) |
| `backend/seed/samples/sources/stamps/sample-4/B/{company,ceo,ceo-table}.png` | B 변형 도장 PNG | 신규 (외부 다운) |
| `backend/seed/samples/sources/signatures/sample-4/B/{ceo,employee}.png` | B 변형 사인 PNG | 신규 (외부 다운) |
| `backend/seed/sample_pdfs/sample-4-complex-A.pdf` | A 변형 PDF | 신규 |
| `backend/seed/sample_pdfs/sample-4-complex-B.pdf` | B 변형 PDF | 신규 |
| `backend/tests/test_gen_stamps.py` | gen_stamps 단위 테스트 | 신규 |
| `backend/tests/test_sample4_html.py` | HTML 콘텐츠 검증 | 신규 |
| `backend/tests/test_sample4_pdf.py` | PDF 렌더 결과 검증 (페이지 수 등) | 신규 |
| `backend/tests/test_sample4_gt.py` | gt.json 스키마/일관성 검증 | 신규 |
| `backend/seed/samples.yaml` | sample-4 메타 entry 추가 | 수정 |
| `backend/seed/README.md` | §10 sample 표에 sample-4 행 추가 | 수정 |
| `backend/scripts/build_samples.py` | sample-4 두 변형 통합 처리 | 수정 |

각 파일 책임 분리:
- `gen_stamps.py` 는 PNG 생성만, HTML/PDF 무관
- `render_sample4.py` 는 HTML→PDF 변환과 A/B 자산 swap 만, 콘텐츠 무관
- HTML 은 콘텐츠+레이아웃, 자산 경로는 상대경로
- gt.json 은 정답지 — 후속 자동 채점의 SSOT

---

## Task 1: Pillow 의존성 추가 + 도장 PNG 생성 함수 (TDD)

**Files:**
- Modify: `backend/pyproject.toml` (dev deps)
- Create: `backend/scripts/gen_stamps.py`
- Create: `backend/tests/test_gen_stamps.py`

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

- [ ] **Step 2: 실패 테스트 작성**

Create `backend/tests/test_gen_stamps.py`:

```python
"""gen_stamps.py — Pillow 도장/사인 PNG 생성기 단위 테스트."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from backend.scripts.gen_stamps import generate_stamp


def test_generate_stamp_creates_transparent_png(tmp_path: Path) -> None:
    out = tmp_path / "company.png"
    generate_stamp(text="(주)스타티오", out_path=out, size=200)
    assert out.exists()
    img = Image.open(out)
    assert img.mode == "RGBA"
    assert img.size == (200, 200)
    # 투명 배경 (모서리 픽셀 alpha == 0)
    assert img.getpixel((0, 0))[3] == 0


def test_generate_stamp_has_red_pixels(tmp_path: Path) -> None:
    out = tmp_path / "company.png"
    generate_stamp(text="(주)스타티오", out_path=out, size=200)
    img = Image.open(out)
    # 도장 색이 빨강 계열 (R 채널 > 150, G/B < 100) 픽셀이 존재해야 함
    pixels = img.load()
    red_count = sum(
        1
        for x in range(img.size[0])
        for y in range(img.size[1])
        if pixels[x, y][3] > 0 and pixels[x, y][0] > 150 and pixels[x, y][1] < 100
    )
    assert red_count > 100
```

- [ ] **Step 3: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest tests/test_gen_stamps.py -v`
Expected: FAIL with `ImportError: cannot import name 'generate_stamp' from 'backend.scripts.gen_stamps'` (또는 `ModuleNotFoundError: backend.scripts.gen_stamps`).

- [ ] **Step 4: 최소 구현 작성**

Create `backend/scripts/gen_stamps.py`:

```python
"""Pillow 로 한국 도장/사인 PNG 자산을 코드 자동 생성."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

STAMP_RED = (200, 16, 46, 255)
DEFAULT_FONT = Path(__file__).resolve().parents[1] / "seed" / "samples" / "fonts" / "Gaegu-Regular.ttf"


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
    try:
        font = ImageFont.truetype(str(DEFAULT_FONT), font_size)
    except OSError:
        font = ImageFont.load_default()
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

- [ ] **Step 5: 폰트 파일 다운로드**

Gaegu (SIL OFL) 폰트를 `backend/seed/samples/fonts/Gaegu-Regular.ttf` 로 다운:

```bash
mkdir -p backend/seed/samples/fonts
curl -L -o backend/seed/samples/fonts/Gaegu-Regular.ttf \
  https://github.com/google/fonts/raw/main/ofl/gaegu/Gaegu-Regular.ttf
ls -la backend/seed/samples/fonts/Gaegu-Regular.ttf
```

기대: `~200KB` 크기 ttf 파일.

라이선스 텍스트도 함께 다운:

```bash
curl -L -o backend/seed/samples/fonts/OFL-Gaegu.txt \
  https://github.com/google/fonts/raw/main/ofl/gaegu/OFL.txt
```

- [ ] **Step 6: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest tests/test_gen_stamps.py -v`
Expected: 2 PASS.

폰트 미발견 시 `ImageFont.load_default()` 로 fallback 하므로 테스트는 통과하나 도장 한글이 깨질 수 있음. 위 Step 5 폰트 다운이 필수 전제.

- [ ] **Step 7: Commit**

```bash
git add backend/pyproject.toml backend/uv.lock backend/scripts/gen_stamps.py \
  backend/tests/test_gen_stamps.py backend/seed/samples/fonts/
git commit -m "feat(sample-4): gen_stamps.py 도장 PNG 생성 + Gaegu 폰트 추가"
```

---

## Task 2: 사인 PNG 생성 함수 추가

**Files:**
- Modify: `backend/scripts/gen_stamps.py`
- Modify: `backend/tests/test_gen_stamps.py`

- [ ] **Step 1: 실패 테스트 추가**

`backend/tests/test_gen_stamps.py` 끝에 추가:

```python
from backend.scripts.gen_stamps import generate_signature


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

Run: `cd backend && uv run pytest tests/test_gen_stamps.py::test_generate_signature_creates_transparent_png -v`
Expected: FAIL with `ImportError: cannot import name 'generate_signature'`.

- [ ] **Step 3: generate_signature 구현 추가**

`backend/scripts/gen_stamps.py` 끝에 추가:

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
    try:
        font = ImageFont.truetype(str(DEFAULT_FONT), font_size)
    except OSError:
        font = ImageFont.load_default()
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

Run: `cd backend && uv run pytest tests/test_gen_stamps.py -v`
Expected: 4 PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/scripts/gen_stamps.py backend/tests/test_gen_stamps.py
git commit -m "feat(sample-4): gen_stamps.py 사인 PNG 생성 함수 추가"
```

---

## Task 3: gen_stamps.py CLI + A 변형 자산 일괄 생성

**Files:**
- Modify: `backend/scripts/gen_stamps.py`
- Modify: `backend/tests/test_gen_stamps.py`
- Create: `backend/seed/samples/sources/stamps/sample-4/A/{company,ceo,ceo-table}.png`
- Create: `backend/seed/samples/sources/signatures/sample-4/A/{ceo,employee}.png`

- [ ] **Step 1: 실패 테스트 추가**

`backend/tests/test_gen_stamps.py` 끝에 추가:

```python
import subprocess
import sys


def test_cli_generates_all_assets(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = subprocess.run(
        [sys.executable, "-m", "backend.scripts.gen_stamps", "--out-root", str(tmp_path / "out")],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parents[2],
    )
    assert result.returncode == 0, result.stderr
    out_root = tmp_path / "out"
    expected = [
        "stamps/sample-4/A/company.png",
        "stamps/sample-4/A/ceo.png",
        "stamps/sample-4/A/ceo-table.png",
        "signatures/sample-4/A/ceo.png",
        "signatures/sample-4/A/employee.png",
    ]
    for rel in expected:
        assert (out_root / rel).exists(), f"missing: {rel}"
```

- [ ] **Step 2: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest tests/test_gen_stamps.py::test_cli_generates_all_assets -v`
Expected: FAIL — CLI entrypoint 미구현.

- [ ] **Step 3: CLI main 추가**

`backend/scripts/gen_stamps.py` 끝에 추가:

```python
import argparse


def _generate_a_variant(out_root: Path) -> None:
    stamps_dir = out_root / "stamps" / "sample-4" / "A"
    sigs_dir = out_root / "signatures" / "sample-4" / "A"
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
        default=Path(__file__).resolve().parents[1] / "seed" / "samples" / "sources",
        help="자산 출력 루트 (default: backend/seed/samples/sources/)",
    )
    args = parser.parse_args(argv)
    _generate_a_variant(args.out_root)
    print(f"OK 5 PNG generated under {args.out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest tests/test_gen_stamps.py -v`
Expected: 5 PASS.

- [ ] **Step 5: 실제 자산 생성 (default 경로)**

```bash
cd backend && uv run python -m backend.scripts.gen_stamps
ls backend/seed/samples/sources/stamps/sample-4/A/
ls backend/seed/samples/sources/signatures/sample-4/A/
```

기대: 각 디렉토리에 명시된 PNG 파일 존재.

- [ ] **Step 6: Commit (코드 + 자산)**

```bash
git add backend/scripts/gen_stamps.py backend/tests/test_gen_stamps.py \
  backend/seed/samples/sources/stamps/sample-4/A/ \
  backend/seed/samples/sources/signatures/sample-4/A/
git commit -m "feat(sample-4): gen_stamps CLI + A 변형 도장/사인 PNG 5개 생성"
```

---

## Task 4: HTML 골격 작성 (본문 콘텐츠 + 별지)

**Files:**
- Create: `backend/seed/samples/sample-4-complex.html`
- Create: `backend/tests/test_sample4_html.py`

- [ ] **Step 1: 실패 테스트 작성**

Create `backend/tests/test_sample4_html.py`:

```python
"""sample-4-complex.html 콘텐츠 검증."""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
HTML_PATH = REPO_ROOT / "backend" / "seed" / "samples" / "sample-4-complex.html"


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

Run: `cd backend && uv run pytest tests/test_sample4_html.py -v`
Expected: FAIL — HTML 파일 없음.

- [ ] **Step 3: HTML 작성 (본문 + 별지, 도장/사인 overlay 는 다음 Task)**

Create `backend/seed/samples/sample-4-complex.html`:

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

  <table class="signature-block" style="margin-top: 8px;">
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

Run: `cd backend && uv run pytest tests/test_sample4_html.py -v`
Expected: 3 PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/seed/samples/sample-4-complex.html backend/tests/test_sample4_html.py
git commit -m "feat(sample-4): HTML 골격 작성 (본문 11조항 + 별지 임금명세표)"
```

---

## Task 5: HTML 에 도장/사인/손글씨 특약 overlay 추가

**Files:**
- Modify: `backend/seed/samples/sample-4-complex.html`
- Modify: `backend/tests/test_sample4_html.py`

- [ ] **Step 1: 실패 테스트 추가**

`backend/tests/test_sample4_html.py` 끝에 추가:

```python
def test_html_has_stamp_and_signature_overlays() -> None:
    h = _html()
    # data-asset 속성으로 변형 swap 가능하게 마크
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

Run: `cd backend && uv run pytest tests/test_sample4_html.py -v`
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

서명 표 cell 을 `position: relative` 로 만들고 `<img>` 4개를 absolute 배치. 기존 서명 표를 다음으로 교체:

```html
  <table class="signature-block" style="margin-top: 8px; position: relative;">
    <tr>
      <td style="width:30%;">사용자(갑)</td>
      <td style="position: relative; height: 90px;">
        (주)스타티오 대표이사 김민수 (인)
        <img class="stamp stamp-company" src="./sources/stamps/sample-4/A/company.png" data-asset="stamp-company" alt="회사직인">
        <img class="stamp stamp-ceo" src="./sources/stamps/sample-4/A/ceo.png" data-asset="stamp-ceo" alt="대표인장">
        <img class="sig sig-ceo" src="./sources/signatures/sample-4/A/ceo.png" data-asset="signature-ceo" alt="대표사인">
      </td>
    </tr>
    <tr>
      <td>근로자(을)</td>
      <td style="position: relative; height: 70px;">
        이지영 (인)
        <img class="sig sig-employee" src="./sources/signatures/sample-4/A/employee.png" data-asset="signature-employee" alt="근로자사인">
      </td>
    </tr>
  </table>
```

손글씨 특약을 본문에 추가. 제5조 (임금) 표 바로 다음에 다음 div 추가:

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
        <img class="stamp stamp-ceo-table" src="./sources/stamps/sample-4/A/ceo-table.png" data-asset="stamp-ceo-table" alt="대표인장-표침범" style="position: absolute;">
      </td>
    </tr>
```

- [ ] **Step 4: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest tests/test_sample4_html.py -v`
Expected: 6 PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/seed/samples/sample-4-complex.html backend/tests/test_sample4_html.py
git commit -m "feat(sample-4): HTML 도장/사인 overlay + 손글씨 특약 3줄 + 표 셀 침범"
```

---

## Task 6: render_sample4.py — Playwright 로 A/B 변형 PDF 렌더

**Files:**
- Create: `backend/scripts/render_sample4.py`
- Create: `backend/tests/test_sample4_pdf.py`

- [ ] **Step 1: 실패 테스트 작성**

Create `backend/tests/test_sample4_pdf.py`:

```python
"""sample-4 PDF 렌더 결과 검증."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader

REPO_ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = REPO_ROOT / "backend" / "seed" / "sample_pdfs"


def _run_render(variant: str) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "backend.scripts.render_sample4", "--variant", variant],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("variant", ["A"])
def test_render_produces_two_page_pdf(variant: str) -> None:
    _run_render(variant)
    pdf_path = PDF_DIR / f"sample-4-complex-{variant}.pdf"
    assert pdf_path.exists()
    reader = PdfReader(str(pdf_path))
    assert len(reader.pages) == 2


@pytest.mark.parametrize("variant", ["A"])
def test_render_pdf_contains_dummy_text(variant: str) -> None:
    pdf_path = PDF_DIR / f"sample-4-complex-{variant}.pdf"
    reader = PdfReader(str(pdf_path))
    full_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    for keyword in ["(주)스타티오", "이지영", "2,800,000", "임금명세표"]:
        assert keyword in full_text, f"missing keyword in PDF: {keyword}"
```

B 변형 테스트는 외부 자산이 commit 된 후 (Task 7) 활성화되므로 Task 6 단계에선 A 만 parametrize.

- [ ] **Step 2: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest tests/test_sample4_pdf.py -v`
Expected: FAIL — render_sample4 미존재.

- [ ] **Step 3: render_sample4.py 작성**

Create `backend/scripts/render_sample4.py`:

```python
"""Playwright 로 sample-4 HTML 을 A/B 변형 PDF 로 렌더.

variant 별로 도장/사인 자산 폴더를 swap 한 임시 HTML 을 만든 후 PDF 출력.
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
HTML_SRC = REPO_ROOT / "backend" / "seed" / "samples" / "sample-4-complex.html"
SAMPLES_DIR = REPO_ROOT / "backend" / "seed" / "samples"
OUT_DIR = REPO_ROOT / "backend" / "seed" / "sample_pdfs"


def _swap_variant(html: str, variant: str) -> str:
    if variant == "A":
        return html
    return html.replace("/sample-4/A/", f"/sample-4/{variant}/")


def render(variant: str) -> Path:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "FAIL playwright not installed. install: uv sync --dev && playwright install chromium",
            file=sys.stderr,
        )
        raise SystemExit(2)
    if not HTML_SRC.exists():
        raise SystemExit(f"FAIL HTML not found: {HTML_SRC}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = OUT_DIR / f"sample-4-complex-{variant}.pdf"
    html_text = _swap_variant(HTML_SRC.read_text(encoding="utf-8"), variant)

    with tempfile.TemporaryDirectory(dir=SAMPLES_DIR) as tmpdir:
        tmp_html = Path(tmpdir) / "sample-4-complex.html"
        tmp_html.write_text(html_text, encoding="utf-8")
        # fonts/sources 디렉토리 심볼릭 링크 또는 복사
        for sub in ["fonts", "sources"]:
            src = SAMPLES_DIR / sub
            dst = Path(tmpdir) / sub
            if src.exists():
                shutil.copytree(src, dst)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                page.goto(tmp_html.as_uri())
                page.pdf(path=str(pdf_path), format="A4", print_background=True)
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

Run: `cd backend && uv run pytest tests/test_sample4_pdf.py -v`
Expected: 2 PASS.

- [ ] **Step 6: PDF 산출물 확인**

```bash
ls -la backend/seed/sample_pdfs/sample-4-complex-A.pdf
```

기대: 수십~수백 KB PDF 파일.

- [ ] **Step 7: Commit**

```bash
git add backend/scripts/render_sample4.py backend/tests/test_sample4_pdf.py \
  backend/seed/sample_pdfs/sample-4-complex-A.pdf
git commit -m "feat(sample-4): render_sample4 Playwright 렌더러 + A 변형 PDF 출력"
```

---

## Task 7: B 변형 외부 자산 다운로드 + B 변형 PDF 렌더

**Files:**
- Create: `backend/seed/samples/sources/stamps/sample-4/B/{company,ceo,ceo-table}.png` (외부 도구로 사용자 다운)
- Create: `backend/seed/samples/sources/signatures/sample-4/B/{ceo,employee}.png` (외부 도구)
- Modify: `backend/tests/test_sample4_pdf.py` — B variant 활성화

- [ ] **Step 1: 외부 도구로 자산 다운로드 (사용자 작업)**

다음 5개 PNG 를 외부 무료 도구로 만들어 지정 경로에 저장:

| 경로 | 도구 | 입력 |
| -- | -- | -- |
| `backend/seed/samples/sources/stamps/sample-4/B/company.png` | stampng.com | 회사명 "(주)스타티오" 원형 도장 |
| `backend/seed/samples/sources/stamps/sample-4/B/ceo.png` | stampng.com | 대표명 "김민수" 원형 도장 |
| `backend/seed/samples/sources/stamps/sample-4/B/ceo-table.png` | stampng.com | 대표명 "김민수" 작은 도장 (별지 표 셀 침범용) |
| `backend/seed/samples/sources/signatures/sample-4/B/ceo.png` | signature.com 또는 손글씨 사인 생성기 | "김민수" 사인 |
| `backend/seed/samples/sources/signatures/sample-4/B/employee.png` | 같은 도구 | "이지영" 사인 |

각 PNG 는 투명 배경 권장. 사용 도구 약관 확인 (stampng.com 은 개인 사용 free, 상업/발표 사용 시 약관 재확인).

- [ ] **Step 2: 자산 5개 모두 존재 확인**

```bash
ls -la backend/seed/samples/sources/stamps/sample-4/B/
ls -la backend/seed/samples/sources/signatures/sample-4/B/
```

기대: 5개 PNG 파일.

- [ ] **Step 3: 테스트 활성화**

`backend/tests/test_sample4_pdf.py` 의 두 `parametrize` 데코레이터를 `["A"]` 에서 `["A", "B"]` 로 변경:

```python
@pytest.mark.parametrize("variant", ["A", "B"])
def test_render_produces_two_page_pdf(variant: str) -> None:
    ...

@pytest.mark.parametrize("variant", ["A", "B"])
def test_render_pdf_contains_dummy_text(variant: str) -> None:
    ...
```

- [ ] **Step 4: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest tests/test_sample4_pdf.py -v`
Expected: 4 PASS.

- [ ] **Step 5: B 변형 PDF 시각 확인**

```bash
ls -la backend/seed/sample_pdfs/sample-4-complex-B.pdf
```

PDF viewer 로 열어 도장/사인이 실제로 들어갔는지 시각 확인. 사용자가 PDF 검토 후 OK.

- [ ] **Step 6: Commit (자산 + PDF + test 활성화)**

```bash
git add backend/seed/samples/sources/stamps/sample-4/B/ \
  backend/seed/samples/sources/signatures/sample-4/B/ \
  backend/seed/sample_pdfs/sample-4-complex-B.pdf \
  backend/tests/test_sample4_pdf.py
git commit -m "feat(sample-4): B 변형 외부 도장/사인 자산 + B PDF 렌더"
```

---

## Task 8: Ground truth JSON 작성

**Files:**
- Create: `backend/seed/samples/sample-4-complex.gt.json`
- Create: `backend/tests/test_sample4_gt.py`

- [ ] **Step 1: 실패 테스트 작성**

Create `backend/tests/test_sample4_gt.py`:

```python
"""sample-4-complex.gt.json 스키마 / 일관성 검증."""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
GT_PATH = REPO_ROOT / "backend" / "seed" / "samples" / "sample-4-complex.gt.json"
HTML_PATH = REPO_ROOT / "backend" / "seed" / "samples" / "sample-4-complex.html"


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
    assert f"{f['monthly_wage']:,}" in html  # 2,800,000


def test_gt_stamp_and_signature_counts() -> None:
    gt = _gt()
    # 회사 직인 1, 대표 인장 page 1, 대표 인장 page 2 (표 침범) = 3
    assert len(gt["stamps"]) == 3
    assert sum(1 for s in gt["stamps"] if s["overlaps_table"]) == 2
    assert len(gt["signatures"]) == 2


def test_gt_handwritten_clauses_in_html() -> None:
    gt = _gt()
    html = HTML_PATH.read_text(encoding="utf-8")
    assert len(gt["handwritten_clauses"]) == 3
    for clause in gt["handwritten_clauses"]:
        # gt 의 특약 텍스트가 HTML 에 (정확히 또는 ※ prefix 와 함께) 존재해야 함
        assert clause in html, f"handwritten clause missing in HTML: {clause}"


def test_gt_payroll_table_sum_consistency() -> None:
    gt = _gt()
    payroll = gt["tables"][0]["rows"]
    items = {r["항목"]: r["금액"] for r in payroll}
    expected_total = items["기본급"] + items["식대"] + items["교통비"] + items["국민연금"] + items["건강보험"] + items["소득세"]
    assert items["실수령"] == expected_total, f"payroll sum mismatch: expected {expected_total}, got {items['실수령']}"
```

- [ ] **Step 2: 테스트 실행하여 실패 확인**

Run: `cd backend && uv run pytest tests/test_sample4_gt.py -v`
Expected: FAIL — gt.json 미존재.

- [ ] **Step 3: gt.json 작성**

Create `backend/seed/samples/sample-4-complex.gt.json`:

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

`gt.json` 의 손글씨 특약 텍스트가 HTML 에 정확히 들어있는지 확인하려면 Task 5 의 HTML 의 `※ ` prefix 를 빼고 (또는 gt 에 포함하여) 매칭. 테스트는 `clause in html` substring 매치이므로 HTML 의 `※ 수습기간 6개월, 수습 중 임금 80%` 에 gt 의 `수습기간 6개월, 수습 중 임금 80%` 가 포함되므로 통과.

- [ ] **Step 4: 테스트 실행하여 통과 확인**

Run: `cd backend && uv run pytest tests/test_sample4_gt.py -v`
Expected: 6 PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/seed/samples/sample-4-complex.gt.json backend/tests/test_sample4_gt.py
git commit -m "feat(sample-4): ground truth JSON + 스키마/HTML 일관성 검증"
```

---

## Task 9: README + samples.yaml + build_samples.py 통합

**Files:**
- Modify: `backend/seed/README.md`
- Modify: `backend/seed/samples.yaml`
- Modify: `backend/scripts/build_samples.py`

- [ ] **Step 1: 기존 samples.yaml 확인**

```bash
cat backend/seed/samples.yaml
```

현 entry 형식을 본 후, sample-4 entry 를 동일 형식으로 추가.

- [ ] **Step 2: samples.yaml 에 sample-4 entry 추가**

`backend/seed/samples.yaml` 끝에 다음 entry 추가 (기존 sample-3 항목 다음):

```yaml
- id: sample-4-complex
  title: 도장·사인·손글씨 혼재 — 마케팅 매니저 (회색지대)
  industry: 마케팅
  contract_type: labor_regular
  risk_tier: medium
  html_path: backend/seed/samples/sample-4-complex.html
  pdf_path: backend/seed/sample_pdfs/sample-4-complex-A.pdf
  prebaked_report_id: null
  display_order: 4
```

기존 entry 의 필드 명/형식이 다르면 그쪽에 맞춰 수정.

- [ ] **Step 3: build_samples.py 의 SAMPLE_IDS 확장**

`backend/scripts/build_samples.py` line 24:

```python
SAMPLE_IDS = ("sample-1-normal", "sample-2-warn", "sample-3-violation", "sample-4-complex-A", "sample-4-complex-B")
```

`_build_with_playwright` 는 sample-4 의 두 변형을 별도 처리해야 하므로 분기 추가. line 64 이후 `for sid in SAMPLE_IDS:` 루프 안에서 sample-4 만 다른 스크립트 호출:

```python
            for sid in SAMPLE_IDS:
                if sid.startswith("sample-4-complex-"):
                    variant = sid.split("-")[-1]
                    from backend.scripts.render_sample4 import render
                    render(variant)
                    print(f"OK {sid}.pdf (via render_sample4)")
                    continue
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
```

`_use_existing` 는 sample-4 의 PDF 가 `data/seeds/samples/sources/` 에 있다고 가정하므로, sample-4 의 source 위치는 `backend/seed/sample_pdfs/` (이미 commit 됨) 그대로 쓰도록 별도 분기:

```python
def _use_existing() -> int:
    if not SOURCE_PDF_DIR.exists():
        print(f"FAIL source dir not found: {SOURCE_PDF_DIR}", file=sys.stderr)
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    missing: list[str] = []
    for sid in SAMPLE_IDS:
        if sid.startswith("sample-4-complex-"):
            # sample-4 변형은 backend/seed/sample_pdfs/ 에 직접 commit 됨
            target = OUT_DIR / f"{sid}.pdf"
            if not target.exists():
                missing.append(str(target))
            else:
                print(f"OK {sid}.pdf ({target.stat().st_size} bytes)")
            continue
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
```

- [ ] **Step 4: build_samples.py 동작 확인**

```bash
cd backend && uv run python -m backend.scripts.build_samples
```

기대: sample-1~3 + sample-4-complex-A + sample-4-complex-B 모두 OK 출력.

- [ ] **Step 5: README 업데이트**

`backend/seed/README.md` §10 의 sample 표에 sample-4 행 추가:

```markdown
| sample-4-complex | 도장·사인·손글씨 혼재 — 마케팅 매니저 | medium | L3 강도 OCR 시험대 (도장 2 + 사인 2 + 손글씨 특약 3 + 표 침범). A/B 두 변형 (`-A.pdf` 코드 자동, `-B.pdf` 외부 도구) |
```

§10 본문 끝에 sample-4 보조 설명 추가:

```markdown
### 10.1 sample-4-complex 두 변형

sample-4 는 도장/사인 자산 생성 방식이 다른 두 PDF 변형을 가진다.

| 변형 | 자산 출처 | 산출 PDF |
|---|---|---|
| A | `backend/scripts/gen_stamps.py` (Pillow) | `backend/seed/sample_pdfs/sample-4-complex-A.pdf` |
| B | 외부 도구 (stampng.com 등) | `backend/seed/sample_pdfs/sample-4-complex-B.pdf` |

ground truth: `backend/seed/samples/sample-4-complex.gt.json` (후속 자동 채점 base).

폰트: Gaegu (SIL OFL), `backend/seed/samples/fonts/Gaegu-Regular.ttf`.
```

- [ ] **Step 6: 통합 commit**

```bash
git add backend/seed/samples.yaml backend/scripts/build_samples.py backend/seed/README.md
git commit -m "feat(sample-4): build_samples 통합 + samples.yaml 등록 + README §10 갱신"
```

---

## DoD (완료 기준 — Task 9 완료 후 일괄 검증)

- [ ] `uv run pytest backend/tests/test_gen_stamps.py backend/tests/test_sample4_html.py backend/tests/test_sample4_pdf.py backend/tests/test_sample4_gt.py -v` 모두 PASS
- [ ] `backend/seed/sample_pdfs/sample-4-complex-A.pdf` 존재, 2 페이지, PDF viewer 시각 확인 (도장 2 + 사인 2 + 손글씨 특약 3 + 표 셀 도장 침범)
- [ ] `backend/seed/sample_pdfs/sample-4-complex-B.pdf` 존재, 2 페이지, 동일 시각 확인
- [ ] `backend/seed/samples/sample-4-complex.gt.json` 모든 필드 채움
- [ ] `gen_stamps.py` 와 `render_sample4.py` 가 reproducible (동일 입력 → 동일 출력)
- [ ] Gaegu 폰트 OFL 라이선스 파일 commit 됨 (`backend/seed/samples/fonts/OFL-Gaegu.txt`)
- [ ] B 변형 외부 도구 (stampng.com 등) 약관 확인 결과 메모 (block 사유 또는 OK 이유)
- [ ] `backend/seed/README.md` §10 에 sample-4 행 + §10.1 보조 설명 추가
- [ ] `backend/seed/samples.yaml` 에 sample-4 entry 추가
- [ ] `cd backend && uv run python -m backend.scripts.build_samples` 가 5 PDF 모두 OK 출력
- [ ] `cd backend && uv run ruff check . && uv run mypy --strict scripts/gen_stamps.py scripts/render_sample4.py` 통과
- [ ] PDF 두 변형 시각 비교 후 발표 채택본 결정 기록 (DECISIONS.md 또는 별도 메모)

---

## Self-Review

**1. Spec coverage:**
- §2 산출물 → Task 1~9 모두 cover
- §3 본문 콘텐츠 → Task 4 (HTML 골격) + Task 8 (gt.json) — 회색지대 특약 3줄도 매핑됨
- §4 L3 시각 효과 → Task 5 (도장/사인/손글씨 overlay) + Task 4 (별지 페이지 break) + Task 5 (표 셀 도장 침범)
- §5 도장/사인 PNG (A·B 두 방식) → Task 1~3 (A) + Task 7 (B)
- §6 ground truth 스키마 → Task 8
- §7 작업 순서 → Task 분해 순서 일치
- §8 DoD → Plan 의 DoD 섹션과 1:1 대응
- §9 Out of scope → 명시적으로 제외 (API 호출, 메트릭 등)

**2. Placeholder scan:**
- Task 9 Step 2 의 `prebaked_report_id: null` 은 의도된 값 (samples.yaml 기존 패턴 따름)
- 다른 TBD/TODO 없음

**3. Type consistency:**
- `generate_stamp(text, out_path, size, blur_radius, alpha)` 시그니처가 Task 1, 3 에서 일치
- `generate_signature(name, out_path, width, height, font_size)` Task 2, 3 일치
- `render(variant)` Task 6, 9 일치 (Task 9 Step 3 의 build_samples.py 분기에서 import)
- gt.json 키 이름이 Task 8 spec 과 §6 spec 동일

검토 결과 issue 없음.

---

## 참고

- spec: `docs/superpowers/specs/2026-05-14-complex-employment-contract-pdf-design.md`
- 기존 sample-1~3 패턴: `backend/seed/samples/sample-1-normal.html`, `backend/scripts/build_samples.py`
- 폰트 출처: [Gaegu — Google Fonts (SIL OFL)](https://fonts.google.com/specimen/Gaegu)
- 외부 도장 도구 후보: stampng.com, donue.co.kr
