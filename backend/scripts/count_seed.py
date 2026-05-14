from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def count_seed(seeds_dir: Path) -> dict[str, Any]:
    precedents = json.loads((seeds_dir / "precedents.json").read_text(encoding="utf-8"))
    stats = json.loads((seeds_dir / "stat.json").read_text(encoding="utf-8"))
    standards = json.loads((seeds_dir / "standard.json").read_text(encoding="utf-8"))

    prec_by_dim: Counter[str] = Counter(r["dimension_key"] for r in precedents)
    prec_by_court: Counter[str] = Counter(r["court"] for r in precedents)

    stat_by_dim: Counter[str] = Counter(r["dimension_key"] for r in stats)
    stat_by_iy: defaultdict[str, Counter[int]] = defaultdict(Counter)
    for r in stats:
        stat_by_iy[r["industry"]][r["year"]] += 1

    std_by_type: Counter[str] = Counter(r["contract_type"] for r in standards)
    std_by_dim: Counter[str] = Counter()
    for r in standards:
        for d in r.get("dimension_keys", []):
            std_by_dim[d] += 1

    return {
        "precedents": {
            "total": len(precedents),
            "by_dimension": dict(prec_by_dim),
            "by_court": dict(prec_by_court),
        },
        "stats": {
            "total": len(stats),
            "by_dimension": dict(stat_by_dim),
            "by_industry_year": {k: dict(v) for k, v in stat_by_iy.items()},
        },
        "standards": {
            "total": len(standards),
            "by_contract_type": dict(std_by_type),
            "by_dimension": dict(std_by_dim),
        },
    }


def main() -> int:
    seeds_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "seed")
    result = count_seed(seeds_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
