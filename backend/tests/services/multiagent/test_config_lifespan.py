from pathlib import Path

from app.config import get_settings


def test_settings_has_multiagent_fields() -> None:
    get_settings.cache_clear()
    s = get_settings()
    assert s.upstage_chat_cap == 8
    assert s.multi_agent_cell_inflight == 3
    assert s.multi_agent_law_articles_path == "seed/law_articles.json"


def test_resolve_seed_path_relative_anchored_to_backend_root(tmp_path: Path) -> None:
    """상대 경로의 seed file 은 backend root 기준으로 resolve 되어야 함."""
    from app.main import BACKEND_ROOT, _resolve_seed_path

    p = _resolve_seed_path("seed/foo.json")
    assert p == BACKEND_ROOT / "seed" / "foo.json"
    assert p.is_absolute()


def test_resolve_seed_path_absolute_unchanged(tmp_path: Path) -> None:
    """절대 경로는 그대로 반환."""
    from app.main import _resolve_seed_path

    abs_path = tmp_path / "x.json"
    out = _resolve_seed_path(str(abs_path))
    assert out == abs_path
