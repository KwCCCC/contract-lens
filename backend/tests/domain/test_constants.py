from app.domain.constants import DIMENSION_META, RISK_CRITICAL_KEYS


def test_dimension_count_is_10() -> None:
    assert len(DIMENSION_META) == 10


def test_dimension_keys_set() -> None:
    expected = {
        "wage_weekly_rest",
        "annual_leave",
        "probation",
        "penalty_predetermined",
        "dismissal",
        "contract_period",
        "non_compete",
        "overtime_premium",
        "social_insurance",
        "severance_pay",
    }
    assert set(DIMENSION_META.keys()) == expected


def test_risk_critical_keys() -> None:
    expected = frozenset({"penalty_predetermined", "dismissal", "non_compete"})
    actual = RISK_CRITICAL_KEYS
    assert actual == expected
    for key in RISK_CRITICAL_KEYS:
        assert DIMENSION_META[key]["risk_critical"] is True
    for key in set(DIMENSION_META) - RISK_CRITICAL_KEYS:
        assert DIMENSION_META[key]["risk_critical"] is False


def test_dimension_meta_required_fields() -> None:
    for key, meta in DIMENSION_META.items():
        assert "label_ko" in meta
        assert "risk_critical" in meta
        assert isinstance(meta["label_ko"], str)
        assert meta["label_ko"].strip(), f"empty label_ko for {key}"
        assert isinstance(meta["risk_critical"], bool)


def test_korean_labels_match_spec() -> None:
    assert DIMENSION_META["wage_weekly_rest"]["label_ko"] == "임금·주휴수당"
    assert DIMENSION_META["annual_leave"]["label_ko"] == "연차유급휴가"
    assert DIMENSION_META["probation"]["label_ko"] == "수습기간"
    assert DIMENSION_META["penalty_predetermined"]["label_ko"] == "위약금·손해배상 예정"
    assert DIMENSION_META["dismissal"]["label_ko"] == "해고예고·해고사유"
    assert DIMENSION_META["contract_period"]["label_ko"] == "계약기간·갱신"
    assert DIMENSION_META["non_compete"]["label_ko"] == "경업금지"
    assert DIMENSION_META["overtime_premium"]["label_ko"] == "가산수당 (연장/야간/휴일)"
    assert DIMENSION_META["social_insurance"]["label_ko"] == "4대보험"
    assert DIMENSION_META["severance_pay"]["label_ko"] == "퇴직금"
