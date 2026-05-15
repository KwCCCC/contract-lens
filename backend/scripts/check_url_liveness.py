from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from typing import Any

import httpx


def check_urls(urls: Iterable[str], timeout: float = 10.0) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        for url in urls:
            entry: dict[str, Any] = {"url": url}
            try:
                resp = client.head(url)
                if resp.status_code in (404, 405, 403) or resp.status_code >= 500:
                    resp = client.get(url)
                entry["status"] = resp.status_code
                entry["ok"] = 200 <= resp.status_code < 400
                entry["final_url"] = str(resp.url)
            except httpx.RequestError as exc:
                entry["status"] = None
                entry["ok"] = False
                entry["error"] = repr(exc)
            results.append(entry)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(prog="check_url_liveness")
    parser.add_argument("urls", nargs="*", help="URLs (없으면 stdin 의 JSON list)")
    args = parser.parse_args()

    urls: list[str] = args.urls or json.loads(sys.stdin.read())

    results = check_urls(urls)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    failed = [r for r in results if not r["ok"]]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
