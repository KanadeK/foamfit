"""Pure protective-foam cutout geometry."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from foamfit.model import CaseSpec, ItemSpec, RectangleSpec


@dataclass(frozen=True, slots=True)
class PlacedRectangle:
    item_id: str
    x_mm: Decimal
    y_mm: Decimal
    width_mm: Decimal
    height_mm: Decimal
    rotation_deg: int


@dataclass(frozen=True, slots=True)
class PlacedCircle:
    item_id: str
    center_x_mm: Decimal
    center_y_mm: Decimal
    radius_mm: Decimal


PlacedShape = PlacedRectangle | PlacedCircle


def place_item(item: ItemSpec, x_mm: Decimal, y_mm: Decimal, *, rotated: bool) -> PlacedShape:
    """Place an item's cleared cutout using its bounding-box origin."""

    clearance_twice = item.clearance_mm * 2
    if isinstance(item.shape, RectangleSpec):
        if rotated and not item.shape.allow_rotate:
            raise ValueError(f"item {item.id!r} does not allow rotation")
        width = item.shape.height_mm if rotated else item.shape.width_mm
        height = item.shape.width_mm if rotated else item.shape.height_mm
        return PlacedRectangle(
            item_id=item.id,
            x_mm=x_mm,
            y_mm=y_mm,
            width_mm=width + clearance_twice,
            height_mm=height + clearance_twice,
            rotation_deg=90 if rotated else 0,
        )
    if rotated:
        raise ValueError(f"item {item.id!r} circle cannot be rotated")
    radius = item.shape.diameter_mm / 2 + item.clearance_mm
    return PlacedCircle(
        item_id=item.id,
        center_x_mm=x_mm + radius,
        center_y_mm=y_mm + radius,
        radius_mm=radius,
    )


def bounds(shape: PlacedShape) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    """Return left, top, right, and bottom bounds in millimetres."""

    if isinstance(shape, PlacedRectangle):
        return (
            shape.x_mm,
            shape.y_mm,
            shape.x_mm + shape.width_mm,
            shape.y_mm + shape.height_mm,
        )
    return (
        shape.center_x_mm - shape.radius_mm,
        shape.center_y_mm - shape.radius_mm,
        shape.center_x_mm + shape.radius_mm,
        shape.center_y_mm + shape.radius_mm,
    )


def inside_case(shape: PlacedShape, case: CaseSpec) -> bool:
    """Check that a cleared cutout respects every case-edge margin."""

    left, top, right, bottom = bounds(shape)
    return (
        left >= case.edge_margin_mm
        and top >= case.edge_margin_mm
        and right <= case.width_mm - case.edge_margin_mm
        and bottom <= case.height_mm - case.edge_margin_mm
    )


def shape_distance_mm(left: PlacedShape, right: PlacedShape) -> Decimal:
    """Return the non-negative Euclidean distance between cutout boundaries."""

    if isinstance(left, PlacedRectangle) and isinstance(right, PlacedRectangle):
        return _rectangle_distance(left, right)
    if isinstance(left, PlacedCircle) and isinstance(right, PlacedCircle):
        center_distance = _hypot(
            left.center_x_mm - right.center_x_mm,
            left.center_y_mm - right.center_y_mm,
        )
        return max(Decimal(0), center_distance - left.radius_mm - right.radius_mm)
    if isinstance(left, PlacedRectangle) and isinstance(right, PlacedCircle):
        return _circle_rectangle_distance(right, left)
    assert isinstance(left, PlacedCircle) and isinstance(right, PlacedRectangle)
    return _circle_rectangle_distance(left, right)


def shapes_clear(left: PlacedShape, right: PlacedShape, minimum_web_mm: Decimal) -> bool:
    """Check that enough uncut foam remains between two cleared cutouts."""

    return not _interiors_overlap(left, right) and shape_distance_mm(left, right) >= minimum_web_mm


def _interiors_overlap(left: PlacedShape, right: PlacedShape) -> bool:
    if isinstance(left, PlacedRectangle) and isinstance(right, PlacedRectangle):
        return max(left.x_mm, right.x_mm) < min(
            left.x_mm + left.width_mm, right.x_mm + right.width_mm
        ) and max(left.y_mm, right.y_mm) < min(
            left.y_mm + left.height_mm, right.y_mm + right.height_mm
        )
    if isinstance(left, PlacedCircle) and isinstance(right, PlacedCircle):
        return _hypot(
            left.center_x_mm - right.center_x_mm,
            left.center_y_mm - right.center_y_mm,
        ) < (left.radius_mm + right.radius_mm)
    if isinstance(left, PlacedRectangle) and isinstance(right, PlacedCircle):
        return _point_rectangle_distance(right, left) < right.radius_mm
    assert isinstance(left, PlacedCircle) and isinstance(right, PlacedRectangle)
    return _point_rectangle_distance(left, right) < left.radius_mm


def _rectangle_distance(left: PlacedRectangle, right: PlacedRectangle) -> Decimal:
    left_right = left.x_mm + left.width_mm
    right_right = right.x_mm + right.width_mm
    left_bottom = left.y_mm + left.height_mm
    right_bottom = right.y_mm + right.height_mm
    gap_x = max(Decimal(0), right.x_mm - left_right, left.x_mm - right_right)
    gap_y = max(Decimal(0), right.y_mm - left_bottom, left.y_mm - right_bottom)
    return _hypot(gap_x, gap_y)


def _circle_rectangle_distance(circle: PlacedCircle, rectangle: PlacedRectangle) -> Decimal:
    return max(Decimal(0), _point_rectangle_distance(circle, rectangle) - circle.radius_mm)


def _point_rectangle_distance(circle: PlacedCircle, rectangle: PlacedRectangle) -> Decimal:
    right = rectangle.x_mm + rectangle.width_mm
    bottom = rectangle.y_mm + rectangle.height_mm
    gap_x = max(Decimal(0), rectangle.x_mm - circle.center_x_mm, circle.center_x_mm - right)
    gap_y = max(Decimal(0), rectangle.y_mm - circle.center_y_mm, circle.center_y_mm - bottom)
    return _hypot(gap_x, gap_y)


def _hypot(x_mm: Decimal, y_mm: Decimal) -> Decimal:
    return (x_mm * x_mm + y_mm * y_mm).sqrt()
