from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

import chromadb

from app.config import get_settings
from app.domain.indexer import (
    index_precedents_to_chroma,
    index_standards_to_chroma,
    index_stats_to_chroma,
)
from app.domain.seed_loader import load_cases, load_standards, load_stats
from app.logging import get_logger


async def run_prebake(*, chroma_only: bool, dry_run: bool = False) -> None:
    log = get_logger("app.prebake.seed_cli")
    seeds_dir = Path(get_settings().seeds_dir)

    standards = load_standards(seeds_dir / "standard.json")
    cases = load_cases(seeds_dir / "precedents.json")
    stats = load_stats(seeds_dir / "stat.json")

    if dry_run:
        log.info(
            "prebake_dry_run_ok",
            standards=len(standards),
            cases=len(cases),
            stats=len(stats),
        )
        return

    client = chromadb.PersistentClient(path=get_settings().chroma_path)
    await index_standards_to_chroma(client, standards)
    await index_precedents_to_chroma(client, cases)
    await index_stats_to_chroma(client, stats)
    log.info(
        "prebake_chroma_indexed",
        standards=len(standards),
        cases=len(cases),
        stats=len(stats),
        chroma_only=chroma_only,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="app.prebake.seed_cli",
        description="Seed Chroma 적재 CLI (Layer 1 chroma-only)",
    )
    parser.add_argument(
        "--chroma-only",
        action="store_true",
        help="Chroma indexing 만 수행 (sample reports 적재는 Layer 2)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="seed 검증만 수행, 적재 안 함"
    )
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    asyncio.run(run_prebake(chroma_only=args.chroma_only, dry_run=args.dry_run))


if __name__ == "__main__":
    main()
