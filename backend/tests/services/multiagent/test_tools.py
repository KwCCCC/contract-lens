from app.services.multiagent.tools import (
    check_legal_terms,
    normalize_for_substring,
    validate_case_id,
    validate_quote_in_context,
)


def test_check_legal_terms_finds_forbidden() -> None:
    flags = check_legal_terms("본 조항은 위법이며 무효입니다")
    assert "위법" in flags and "무효" in flags


def test_check_legal_terms_clean() -> None:
    flags = check_legal_terms("표준과 차이가 있어 위반 의심")
    assert flags == []


def test_normalize_removes_whitespace_and_punctuation() -> None:
    a = normalize_for_substring("근로자 동의 시, 1주 12시간 한도.")
    b = normalize_for_substring("근로자동의시1주12시간한도")
    assert a == b


def test_validate_quote_substring_match() -> None:
    standards = ["사용자는 근로자의 동의 시 1주 12시간 한도로 연장할 수 있다."]
    assert validate_quote_in_context("근로자의 동의 시 1주 12시간 한도", standards) is True


def test_validate_quote_paraphrase_fails() -> None:
    standards = ["사용자는 근로자의 동의 시 1주 12시간 한도로 연장할 수 있다."]
    assert validate_quote_in_context("근로자 동의하에 12시간까지 가능", standards) is False


def test_validate_case_id_in_set() -> None:
    assert validate_case_id("2024나2013287", {"2024나2013287", "2017다16778"}) is True
    assert validate_case_id("xxx", {"2024나2013287"}) is False
