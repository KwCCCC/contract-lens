from app.api.schemas.report import (
    DistributionPoint,
    PrecedentCell,
    StatCell,
)


def test_distribution_point_basic() -> None:
    p = DistributionPoint(label="x", value_pct=10.5, severity="red")
    assert p.is_user_position is False


def test_distribution_point_user_position() -> None:
    p = DistributionPoint(label="x", value_pct=5, severity="red", is_user_position=True)
    assert p.is_user_position is True


def test_stat_cell_accepts_distribution() -> None:
    cell = StatCell(
        relevant=True,
        distribution=[
            DistributionPoint(label="a", value_pct=80, severity="green"),
            DistributionPoint(label="b", value_pct=15, severity="amber"),
            DistributionPoint(label="c", value_pct=5, severity="red"),
        ],
        meta_note="N=412",
    )
    assert cell.distribution is not None
    assert len(cell.distribution) == 3
    assert cell.meta_note == "N=412"


def test_stat_cell_distribution_optional() -> None:
    cell = StatCell(relevant=False)
    assert cell.distribution is None
    assert cell.meta_note is None


def test_precedent_cell_accepts_similar_cases() -> None:
    cell = PrecedentCell(relevant=True, similar_cases=["서울행정법원 2019구합54891"])
    assert cell.similar_cases == ["서울행정법원 2019구합54891"]


def test_precedent_cell_similar_cases_optional() -> None:
    cell = PrecedentCell(relevant=False)
    assert cell.similar_cases is None
