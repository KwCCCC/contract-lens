from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _stub_bm25_seeds() -> None:  # type: ignore[override]
    """tests/conftest.py 의 stub 을 이 디렉토리에서 비활성화.

    retrieval_dryrun 은 실제 시드 JSON 을 직접 읽으므로 mock 이 없어야 한다.
    """
