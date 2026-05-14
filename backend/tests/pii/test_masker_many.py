from __future__ import annotations

from app.pii.masker import pre_mask_for_external, pre_mask_for_external_many


def test_many_returns_list_and_single_mapping() -> None:
    masked, mapping = pre_mask_for_external_many(
        ["김민수 010-1234-5678", "이영희 010-9999-0000"]
    )
    assert len(masked) == 2
    assert "<PHONE_1>" in masked[0]
    assert "<PHONE_2>" in masked[1]
    assert mapping["<PHONE_1>"] == "010-1234-5678"
    assert mapping["<PHONE_2>"] == "010-9999-0000"


def test_many_dedups_same_raw_across_texts() -> None:
    masked, mapping = pre_mask_for_external_many(
        ["연락처 010-1234-5678", "다시 010-1234-5678"]
    )
    assert masked[0].count("<PHONE_1>") == 1
    assert masked[1].count("<PHONE_1>") == 1
    # 단 1개의 PHONE placeholder
    phone_keys = [k for k in mapping if k.startswith("<PHONE_")]
    assert phone_keys == ["<PHONE_1>"]


def test_many_continuous_counter_across_texts() -> None:
    masked, mapping = pre_mask_for_external_many(
        ["010-1111-1111", "010-2222-2222", "010-3333-3333"]
    )
    assert masked[0] == "<PHONE_1>"
    assert masked[1] == "<PHONE_2>"
    assert masked[2] == "<PHONE_3>"
    assert mapping["<PHONE_3>"] == "010-3333-3333"


def test_many_empty_input_returns_empty() -> None:
    masked, mapping = pre_mask_for_external_many([])
    assert masked == []
    assert mapping == {}


def test_many_single_text_equiv_to_single_api() -> None:
    a_masked, a_mapping = pre_mask_for_external_many(["010-1234-5678 김민수"])
    b_masked, b_mapping = pre_mask_for_external("010-1234-5678 김민수")
    assert a_masked == [b_masked]
    assert a_mapping == b_mapping


def test_many_name_whitelist_dedup_across_texts() -> None:
    masked, mapping = pre_mask_for_external_many(
        ["탄지로 대표", "근로자 탄지로"], name_whitelist=["탄지로"]
    )
    assert all("탄지로" not in m for m in masked)
    assert mapping == {"<NAME_1>": "탄지로"}
