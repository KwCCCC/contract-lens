"""Multi-agent harness wallclock 측정 — 시연 직전 실측 용도.

cell_inflight 값별로 sample PDF 분석 wallclock 측정. 실제 Upstage API 호출.
사용법:
    cd backend && uv run python scripts/measure_multiagent_wallclock.py

환경변수:
    UPSTAGE_API_KEY 필수.
    SAMPLE_PDF (기본: seed/sample_pdfs/sample-1-normal.pdf)
    BACKEND_URL (기본: http://localhost:8000)
    CAPS       (기본: 2,3,5  — cell_inflight_cap 목록)
    RUNS       (기본: 3      — cap 당 반복 횟수)

주의: backend 서버가 별도 프로세스로 실행 중이어야 한다.
      cap 변경 시 backend 환경변수 MULTI_AGENT_CELL_INFLIGHT 를 갱신하고
      서버를 재시작한 뒤 프롬프트에서 Enter 를 누른다.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path

import httpx


SAMPLE_PDF = Path(os.environ.get("SAMPLE_PDF", "seed/sample_pdfs/sample-1-normal.pdf"))
BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")
CELL_INFLIGHT_CAPS = [
    int(x) for x in os.environ.get("CAPS", "2,3,5").split(",")
]
RUNS = int(os.environ.get("RUNS", "3"))


async def measure_one(client: httpx.AsyncClient) -> float:
    """1회 PDF upload + /analyze + SSE stream 끝까지. wallclock(sec) 반환."""
    started = time.monotonic()

    with SAMPLE_PDF.open("rb") as f:
        upload = await client.post(
            f"{BACKEND_URL}/api/v1/analyze",
            files={"file": (SAMPLE_PDF.name, f, "application/pdf")},
        )
    upload.raise_for_status()
    job_id = upload.json()["job_id"]

    async with client.stream(
        "GET", f"{BACKEND_URL}/api/v1/jobs/{job_id}/events"
    ) as r:
        async for line in r.aiter_lines():
            if not line.startswith("data:"):
                continue
            ev = json.loads(line[5:])
            if ev.get("type") in ("done", "error", "cancelled"):
                break

    return time.monotonic() - started


async def main() -> None:
    if not os.environ.get("UPSTAGE_API_KEY"):
        print("ERROR: UPSTAGE_API_KEY 환경변수가 설정되지 않았습니다.")
        return

    print(
        f"sample={SAMPLE_PDF}  runs/cap={RUNS}  caps={CELL_INFLIGHT_CAPS}"
        f"  backend={BACKEND_URL}"
    )

    async with httpx.AsyncClient(timeout=600.0) as client:
        for cap in CELL_INFLIGHT_CAPS:
            print(
                f"\nNOTE: backend 환경변수 MULTI_AGENT_CELL_INFLIGHT={cap} 로 재시작 후 enter 누르세요..."
            )
            input()
            times: list[float] = []
            for i in range(RUNS):
                t = await measure_one(client)
                times.append(t)
                print(f"  cap={cap}  run={i + 1}  {t:.1f}s")
            avg = sum(times) / len(times)
            print(
                f"  cap={cap}: avg={avg:.1f}s  min={min(times):.1f}s  max={max(times):.1f}s"
            )

    print("\n측정 완료.")


if __name__ == "__main__":
    asyncio.run(main())
