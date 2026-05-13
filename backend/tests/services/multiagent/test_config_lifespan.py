from app.config import get_settings


def test_settings_has_multiagent_fields():
    get_settings.cache_clear()
    s = get_settings()
    assert s.upstage_chat_cap == 8
    assert s.multi_agent_cell_inflight == 2
    assert s.multi_agent_law_articles_path == "seed/law_articles.json"
