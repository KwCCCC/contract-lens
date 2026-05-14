from app.pii.masker import pre_mask_for_external


def test_returns_tuple() -> None:
    masked, mapping = pre_mask_for_external("홍길동 010-1234-5678")
    assert isinstance(masked, str)
    assert isinstance(mapping, dict)


def test_phone_replaced_with_placeholder() -> None:
    masked, mapping = pre_mask_for_external("연락처: 010-1234-5678")
    assert "010-1234-5678" not in masked
    assert any("PHONE" in k for k in mapping)
    assert "010-1234-5678" in mapping.values()


def test_placeholder_format_is_deterministic() -> None:
    masked, mapping = pre_mask_for_external("010-1111-1111 그리고 010-2222-2222")
    assert "<PHONE_1>" in masked
    assert "<PHONE_2>" in masked
    assert mapping["<PHONE_1>"] == "010-1111-1111"
    assert mapping["<PHONE_2>"] == "010-2222-2222"


def test_no_pii_returns_original_and_empty_mapping() -> None:
    masked, mapping = pre_mask_for_external("계약 종료일은 2025-12-31 입니다")
    assert masked == "계약 종료일은 2025-12-31 입니다"
    assert mapping == {}


def test_multiple_categories() -> None:
    text = "홍길동 010-1234-5678 hong@example.com 900101-1234567"
    _masked, mapping = pre_mask_for_external(text, name_whitelist=["홍길동"])
    keys = set(mapping.keys())
    assert any("PHONE" in k for k in keys)
    assert any("EMAIL" in k for k in keys)
    assert any("RRN" in k for k in keys)
    assert any("NAME" in k for k in keys)


def test_round_trip_restore() -> None:
    original = "홍길동 010-1234-5678 hong@example.com 900101-1234567"
    masked, mapping = pre_mask_for_external(original)
    restored = masked
    for placeholder, raw in mapping.items():
        restored = restored.replace(placeholder, raw)
    assert restored == original


def test_dedup_same_value_reuses_placeholder() -> None:
    masked, mapping = pre_mask_for_external("010-1234-5678 010-1234-5678")
    assert masked.count("<PHONE_1>") == 2
    assert "<PHONE_2>" not in masked
    assert mapping == {"<PHONE_1>": "010-1234-5678"}


def test_name_whitelist_masks_uncommon_surname() -> None:
    # whitelist 없으면 어떤 이름도 마스킹되지 않는다 — whitelist 가 유일한 NAME 경로.
    text = "탄지로 대표와 체결한다"
    plain, plain_map = pre_mask_for_external(text)
    assert "탄지로" in plain and plain_map == {}

    masked, mapping = pre_mask_for_external(text, name_whitelist=["탄지로"])
    assert "탄지로" not in masked
    assert mapping == {"<NAME_1>": "탄지로"}


def test_name_whitelist_dedup_same_name_repeated() -> None:
    # 같은 화이트리스트 이름이 한 텍스트에 여러 번 나오면 동일 placeholder 재사용.
    masked, mapping = pre_mask_for_external(
        "김민수 그리고 김민수", name_whitelist=["김민수"]
    )
    assert masked.count("<NAME_1>") == 2
    assert mapping == {"<NAME_1>": "김민수"}


def test_name_whitelist_none_keeps_default_behavior() -> None:
    text = "탄지로 대표"
    masked, mapping = pre_mask_for_external(text, name_whitelist=None)
    assert masked == text and mapping == {}


def test_name_whitelist_longer_name_applied_first() -> None:
    masked, mapping = pre_mask_for_external(
        "탄지로 탄지", name_whitelist=["탄지", "탄지로"]
    )
    assert masked == "<NAME_1> <NAME_2>"
    assert mapping == {"<NAME_1>": "탄지로", "<NAME_2>": "탄지"}


def test_common_noun_not_masked_without_whitelist() -> None:
    # 이름 정규식 휴리스틱 제거: 계약서 일반 용어는 NAME 으로 마스킹되지 않는다.
    text = "지급일 주휴수당 지급방법"
    masked, mapping = pre_mask_for_external(text)
    assert masked == text
    assert mapping == {}
