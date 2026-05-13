from __future__ import annotations

import logging
from enum import StrEnum
from pathlib import Path

logger = logging.getLogger(__name__)


class Outcome(StrEnum):
    SUCCESS = "success"
    CANCEL = "cancel"
    FAILED = "failed"
    SIGTERM = "sigterm"


def cleanup_after_pipeline(
    job_id: str, outcome: Outcome, tmp_path: Path
) -> None:
    try:
        tmp_path.unlink(missing_ok=True)
    except OSError as exc:
        logger.warning(
            "tmp unlink failed",
            extra={"job_id": job_id, "outcome": outcome.value, "error": str(exc)},
        )
