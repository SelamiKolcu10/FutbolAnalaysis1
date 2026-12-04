import pytest
from pydantic import ValidationError

from nf_core import DEFAULT_GRID, PitchGrid


def test_default_grid_is_6_by_4() -> None:
    assert (DEFAULT_GRID.columns, DEFAULT_GRID.rows) == (6, 4)
    assert len(DEFAULT_GRID.zones()) == 24


@pytest.mark.parametrize(
    "x,y,zone",
    [(0.0, 0.0, "z0_0"), (105.0, 68.0, "z5_3"), (52.4, 34.0, "z2_2"), (60.0, 40.0, "z3_2")],
)
def test_zone_of(x: float, y: float, zone: str) -> None:
    assert DEFAULT_GRID.zone_of(x, y) == zone


def test_zone_center() -> None:
    assert DEFAULT_GRID.center("z0_0") == pytest.approx((8.75, 8.5))


def test_grid_must_be_positive() -> None:
    with pytest.raises(ValidationError):
        PitchGrid(columns=0, rows=4)


def test_cell_indices() -> None:
    assert DEFAULT_GRID.cell(0.0, 0.0) == (0, 0)
    assert DEFAULT_GRID.cell(105.0, 68.0) == (5, 3)
    assert PitchGrid(columns=16, rows=12).cell(104.9, 0.1) == (15, 0)
