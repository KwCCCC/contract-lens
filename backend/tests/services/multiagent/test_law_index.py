from pathlib import Path

from app.services.multiagent.law_index import LawIndex, load_law_index


def test_load_law_index_from_file(tmp_path: Path) -> None:
    json_path = tmp_path / "law_articles.json"
    json_path.write_text(
        '[{"article_id":"labor_53","law_name":"근로기준법","article_number":"§53",'
        '"label":"연장근로","body":"...","source_url":"https://www.law.go.kr",'
        '"dimension_keys":["overtime_premium"],"category":"labor_law"}]',
        encoding="utf-8",
    )
    idx = load_law_index(json_path)
    assert isinstance(idx, LawIndex)
    article = idx.lookup("labor_53")
    assert article is not None
    assert article.label == "연장근로"
    assert idx.lookup("nonexistent") is None


def test_search_by_dimension_key(tmp_path: Path) -> None:
    json_path = tmp_path / "law_articles.json"
    json_path.write_text(
        '[{"article_id":"a","law_name":"L","article_number":"§1","label":"","body":"한도",'
        '"source_url":"u","dimension_keys":["overtime_premium"],"category":"c"},'
        '{"article_id":"b","law_name":"L","article_number":"§2","label":"","body":"x",'
        '"source_url":"u","dimension_keys":["dismissal"],"category":"c"}]',
        encoding="utf-8",
    )
    idx = load_law_index(json_path)
    assert idx.search("한도", dimension_key="overtime_premium") == ["a"]
    assert idx.search("한도", dimension_key="dismissal") == []
    assert "a" in idx.search("한도")
