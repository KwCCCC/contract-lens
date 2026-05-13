#!/usr/bin/env bash
set -euo pipefail

# Pretendard self-host woff2 (5 weight) fetcher.
# spec-11 §3.5 / D-2.
# 원본: orioncactus/pretendard v1.3.9 — pretendard-std 패키지의 static woff2.
# pretendard-std = KS X 1001 (2350 한글 음절) + Latin = weight 당 ~140KB.
# 출력 파일은 Pretendard-{weight}.woff2 로 rename (acceptance test 호환).
# Idempotent: 결과 파일이 이미 있으면 skip.

VERSION="v1.3.9"
BASE_URL="https://github.com/orioncactus/pretendard/raw/${VERSION}/packages/pretendard-std/dist/web/static/woff2"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${ROOT}/frontend/public/fonts"

mkdir -p "$OUT_DIR"

declare -a MAP=(
  "Regular:400"
  "Medium:500"
  "SemiBold:600"
  "Bold:700"
  "ExtraBold:800"
)

for entry in "${MAP[@]}"; do
  src="${entry%:*}"
  weight="${entry#*:}"
  out="${OUT_DIR}/Pretendard-${weight}.woff2"

  if [ -f "$out" ]; then
    echo "[SKIP]  $out (이미 존재)"
    continue
  fi

  url="${BASE_URL}/PretendardStd-${src}.woff2"
  echo "[FETCH] $url"
  curl -fsSL "$url" -o "$out"
  echo "[OK]    $out ($(stat -f%z "$out") bytes)"
done

echo "[DONE]  $(ls -1 "$OUT_DIR" | wc -l | tr -d ' ') file(s) in $OUT_DIR"
