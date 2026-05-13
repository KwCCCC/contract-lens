from app.pii import patterns as P


def test_exactly_10_patterns() -> None:
    names = [n for n in dir(P) if n.endswith("_PATTERN") and not n.startswith("_")]
    assert len(names) == 10, names


def test_phone_match() -> None:
    assert P.PHONE_PATTERN.search("010-1234-5678")
    assert P.PHONE_PATTERN.search("02-555-1234")


def test_email_match() -> None:
    assert P.EMAIL_PATTERN.search("foo.bar@example.co.kr")


def test_rrn_match() -> None:
    assert P.RRN_PATTERN.search("900101-1234567")


def test_card_match() -> None:
    assert P.CARD_PATTERN.search("4111-1111-1111-1111")


def test_account_min_10_digits() -> None:
    assert P.ACCOUNT_PATTERN.search("1002-123-456789")
    assert not P.ACCOUNT_PATTERN.search("12-345")


def test_biz_number_match() -> None:
    assert P.BIZ_NUMBER_PATTERN.search("123-45-67890")


def test_false_positive_contract_date() -> None:
    assert not P.RRN_PATTERN.search("2025-04-29 체결")
    assert not P.PHONE_PATTERN.search("2025-04-29")


def test_false_positive_postcode() -> None:
    assert not P.ACCOUNT_PATTERN.search("우편번호 06236")
    assert not P.CARD_PATTERN.search("우편번호 06236")


def test_false_positive_employee_id() -> None:
    assert not P.RRN_PATTERN.search("EMP-2024-001")
    assert not P.BIZ_NUMBER_PATTERN.search("EMP-2024-001")


def test_false_positive_amount() -> None:
    assert not P.ACCOUNT_PATTERN.search("급여 1,000,000원")
    assert not P.CARD_PATTERN.search("급여 1,000,000원")


def test_name_pattern_korean() -> None:
    assert P.NAME_PATTERN.search("홍길동")


def test_address_pattern() -> None:
    assert P.ADDRESS_PATTERN.search("서울특별시 강남구 테헤란로 123")


def test_road_address_pattern() -> None:
    assert P.ROAD_ADDRESS_PATTERN.search("테헤란로 152")
