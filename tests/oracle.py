from __future__ import annotations

from decimal import Decimal
from itertools import product

from foamfit.geometry import PlacedShape, inside_case, place_item, shapes_clear
from foamfit.model import ItemSpec, RectangleSpec, Scenario


def brute_force_best_optional_ids(scenario: Scenario) -> tuple[str, ...] | None:
    """Tiny independent oracle used only by solver tests."""

    candidate_sets = [_candidates(scenario, item) for item in scenario.items]
    choices: list[tuple[PlacedShape | None, ...]] = []
    for item, candidates in zip(scenario.items, candidate_sets, strict=True):
        choices.append(candidates if item.required else (*candidates, None))

    best_key: tuple[int, int, tuple[str, ...]] | None = None
    best_ids: tuple[str, ...] | None = None
    for combination in product(*choices):
        placed = [shape for shape in combination if shape is not None]
        if not _pairwise_clear(placed, scenario.case.minimum_web_mm):
            continue
        selected = tuple(
            sorted(
                item.id
                for item, shape in zip(scenario.items, combination, strict=True)
                if not item.required and shape is not None
            )
        )
        priority = sum(
            item.priority for item in scenario.items if not item.required and item.id in selected
        )
        key = (-priority, -len(selected), selected)
        if best_key is None or key < best_key:
            best_key = key
            best_ids = selected
    return best_ids


def _candidates(scenario: Scenario, item: ItemSpec) -> tuple[PlacedShape, ...]:
    case = scenario.case
    rotations = (
        (False, True)
        if isinstance(item.shape, RectangleSpec) and item.shape.allow_rotate
        else (False,)
    )
    values_x = _grid(case.edge_margin_mm, case.width_mm, case.grid_step_mm)
    values_y = _grid(case.edge_margin_mm, case.height_mm, case.grid_step_mm)
    candidates = []
    for y_mm, x_mm, rotated in product(values_y, values_x, rotations):
        placed = place_item(item, x_mm, y_mm, rotated=rotated)
        if inside_case(placed, case) and placed not in candidates:
            candidates.append(placed)
    return tuple(candidates)


def _grid(start: Decimal, stop: Decimal, step: Decimal) -> tuple[Decimal, ...]:
    values = []
    value = start
    while value <= stop:
        values.append(value)
        value += step
    return tuple(values)


def _pairwise_clear(shapes: list[PlacedShape], minimum_web_mm: Decimal) -> bool:
    return all(
        shapes_clear(left, right, minimum_web_mm)
        for index, left in enumerate(shapes)
        for right in shapes[index + 1 :]
    )
