from __future__ import annotations

from decimal import Decimal

import pytest

from foamfit.geometry import (
    PlacedCircle,
    PlacedRectangle,
    bounds,
    inside_case,
    place_item,
    shape_distance_mm,
    shapes_clear,
)
from foamfit.model import CaseSpec, CircleSpec, ItemSpec, RectangleSpec


def d(value: str | int) -> Decimal:
    return Decimal(str(value))


@pytest.fixture
def case() -> CaseSpec:
    return CaseSpec(
        width_mm=d(200),
        height_mm=d(120),
        foam_depth_mm=d(50),
        edge_margin_mm=d(10),
        minimum_web_mm=d(8),
        minimum_floor_mm=d(10),
        grid_step_mm=d(5),
        max_states=10_000,
    )


def rectangle_item(*, clearance: int = 2, rotate: bool = True) -> ItemSpec:
    return ItemSpec(
        id="rect",
        label="Rectangle",
        required=True,
        priority=0,
        cut_depth_mm=d(30),
        clearance_mm=d(clearance),
        shape=RectangleSpec(width_mm=d(40), height_mm=d(20), allow_rotate=rotate),
    )


def circle_item(*, clearance: int = 2) -> ItemSpec:
    return ItemSpec(
        id="circle",
        label="Circle",
        required=True,
        priority=0,
        cut_depth_mm=d(30),
        clearance_mm=d(clearance),
        shape=CircleSpec(diameter_mm=d(20)),
    )


def test_rectangle_placement_adds_clearance_and_rotation() -> None:
    normal = place_item(rectangle_item(), d(10), d(15), rotated=False)
    rotated = place_item(rectangle_item(), d(10), d(15), rotated=True)

    assert normal == PlacedRectangle("rect", d(10), d(15), d(44), d(24), 0)
    assert rotated == PlacedRectangle("rect", d(10), d(15), d(24), d(44), 90)


def test_rotation_is_rejected_when_item_does_not_allow_it() -> None:
    with pytest.raises(ValueError, match="does not allow rotation"):
        place_item(rectangle_item(rotate=False), d(0), d(0), rotated=True)


def test_circle_placement_uses_bounding_origin_and_clearance() -> None:
    placed = place_item(circle_item(clearance=3), d(10), d(20), rotated=False)

    assert placed == PlacedCircle("circle", d(23), d(33), d(13))
    assert bounds(placed) == (d(10), d(20), d(36), d(46))


def test_circle_rejects_rotation() -> None:
    with pytest.raises(ValueError, match="circle cannot be rotated"):
        place_item(circle_item(), d(0), d(0), rotated=True)


def test_case_bounds_include_the_edge_margin(case: CaseSpec) -> None:
    exact = PlacedRectangle("a", d(10), d(10), d(180), d(100), 0)
    outside = PlacedRectangle("a", d("9.9"), d(10), d(180), d(100), 0)

    assert inside_case(exact, case)
    assert not inside_case(outside, case)


def test_rectangle_distance_handles_axis_and_diagonal_gaps() -> None:
    left = PlacedRectangle("left", d(0), d(0), d(10), d(10), 0)
    horizontal = PlacedRectangle("right", d(16), d(0), d(10), d(10), 0)
    diagonal = PlacedRectangle("diagonal", d(13), d(14), d(10), d(10), 0)

    assert shape_distance_mm(left, horizontal) == d(6)
    assert shape_distance_mm(left, diagonal) == d(5)


def test_overlapping_rectangles_have_zero_distance() -> None:
    left = PlacedRectangle("left", d(0), d(0), d(10), d(10), 0)
    overlap = PlacedRectangle("right", d(9), d(3), d(10), d(10), 0)

    assert shape_distance_mm(left, overlap) == d(0)


def test_zero_web_allows_touching_but_never_internal_overlap() -> None:
    left = PlacedRectangle("left", d(0), d(0), d(10), d(10), 0)
    touching = PlacedRectangle("touching", d(10), d(0), d(10), d(10), 0)
    overlapping = PlacedRectangle("overlap", d(9), d(0), d(10), d(10), 0)

    assert shapes_clear(left, touching, d(0))
    assert not shapes_clear(left, overlapping, d(0))


def test_circle_distance_subtracts_both_radii() -> None:
    left = PlacedCircle("left", d(5), d(5), d(5))
    right = PlacedCircle("right", d(18), d(5), d(4))

    assert shape_distance_mm(left, right) == d(4)


def test_circle_rectangle_distance_uses_nearest_edge_or_corner() -> None:
    rectangle = PlacedRectangle("rect", d(0), d(0), d(10), d(10), 0)
    beside = PlacedCircle("circle", d(15), d(5), d(2))
    diagonal = PlacedCircle("diagonal", d(13), d(14), d(2))

    assert shape_distance_mm(rectangle, beside) == d(3)
    assert shape_distance_mm(rectangle, diagonal) == d(3)
    assert shape_distance_mm(diagonal, rectangle) == d(3)


def test_minimum_web_accepts_exact_clearance_and_rejects_less() -> None:
    left = PlacedRectangle("left", d(0), d(0), d(10), d(10), 0)
    exact = PlacedRectangle("exact", d(18), d(0), d(10), d(10), 0)
    short = PlacedRectangle("short", d("17.999"), d(0), d(10), d(10), 0)

    assert shapes_clear(left, exact, d(8))
    assert not shapes_clear(left, short, d(8))
