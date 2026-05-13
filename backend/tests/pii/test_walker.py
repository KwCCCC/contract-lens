from app.pii.masker import pre_mask_for_external
from app.pii.walker import restore_for_live


def test_walker_restores_paragraph_text() -> None:
    clean = {
        "paragraphs": [{"text": "임차인 <NAME_1> 의 보증금"}],
        "marks": [],
        "comparison": {"rows": []},
        "commentary": [],
        "summary": "",
    }
    parties = {"<NAME_1>": "홍길동"}
    live = restore_for_live(clean, parties)
    assert live["paragraphs"][0]["text"] == "임차인 홍길동 의 보증금"


def test_walker_restores_marks_text() -> None:
    clean = {
        "paragraphs": [],
        "marks": [{"text": "연락처: <PHONE_1>"}],
        "comparison": {"rows": []},
        "commentary": [],
        "summary": "",
    }
    parties = {"<PHONE_1>": "010-1234-5678"}
    live = restore_for_live(clean, parties)
    assert live["marks"][0]["text"] == "연락처: 010-1234-5678"


def test_walker_restores_comparison_cells() -> None:
    clean = {
        "paragraphs": [],
        "marks": [],
        "comparison": {"rows": [{"cells": [{"display_text": "<NAME_1> 서명"}]}]},
        "commentary": [],
        "summary": "",
    }
    parties = {"<NAME_1>": "홍길동"}
    live = restore_for_live(clean, parties)
    assert live["comparison"]["rows"][0]["cells"][0]["display_text"] == "홍길동 서명"


def test_walker_restores_summary() -> None:
    clean = {
        "paragraphs": [],
        "marks": [],
        "comparison": {"rows": []},
        "commentary": [],
        "summary": "<NAME_1> 계약 요약",
    }
    live = restore_for_live(clean, {"<NAME_1>": "김철수"})
    assert live["summary"] == "김철수 계약 요약"


def test_walker_restores_commentary_body() -> None:
    clean = {
        "paragraphs": [],
        "marks": [],
        "comparison": {"rows": []},
        "commentary": [{"body": "임차인 <NAME_1> 에게 유리"}],
        "summary": "",
    }
    live = restore_for_live(clean, {"<NAME_1>": "박영희"})
    assert live["commentary"][0]["body"] == "임차인 박영희 에게 유리"


def test_walker_no_raise_on_missing_placeholder() -> None:
    clean = {
        "paragraphs": [{"text": "임차인 <NAME_99>"}],
        "marks": [],
        "comparison": {"rows": []},
        "commentary": [],
        "summary": "",
    }
    live = restore_for_live(clean, {"<NAME_1>": "홍길동"})
    assert live["paragraphs"][0]["text"] == "임차인 <NAME_99>"


def test_walker_handles_empty_dict() -> None:
    assert restore_for_live({}, {}) == {}


def test_round_trip_six_fields_identity() -> None:
    original_text = "임차인 홍길동 010-1234-5678 hong@example.com"
    masked, mapping = pre_mask_for_external(original_text)
    clean = {
        "paragraphs": [{"text": masked}],
        "marks": [{"text": masked}],
        "comparison": {"rows": [{"cells": [{"display_text": masked}]}]},
        "commentary": [{"body": masked}],
        "summary": masked,
    }
    live = restore_for_live(clean, mapping)
    assert live["paragraphs"][0]["text"] == original_text
    assert live["marks"][0]["text"] == original_text
    assert live["comparison"]["rows"][0]["cells"][0]["display_text"] == original_text
    assert live["commentary"][0]["body"] == original_text
    assert live["summary"] == original_text
