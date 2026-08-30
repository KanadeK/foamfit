"""Deterministic exact item selection and canonical grid placement."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from itertools import combinations

from foamfit.geometry import (
    PlacedShape,
    bounds,
    place_item,
    shapes_clear,
)
from foamfit.model import ItemSpec, RectangleSpec, Scenario


class SolveStatus(StrEnum):
    OPTIMAL = "optimal"
    INFEASIBLE = "infeasible"
    SEARCH_EXHAUSTED = "search_exhausted"


@dataclass(frozen=True, slots=True)
class SolveResult:
    status: SolveStatus
    placements: tuple[PlacedShape, ...]
    explored_states: int
    selected_optional_ids: tuple[str, ...]
    selected_priority: int
    explanation: str


@dataclass(slots=True)
class _SearchBudget:
    limit: int
    explored: int = 0

    def consume(self) -> None:
        if self.explored >= self.limit:
            raise _BudgetExhausted
        self.explored += 1


class _BudgetExhausted(Exception):
    pass


def solve(scenario: Scenario) -> SolveResult:
    """Choose the best feasible optional set and its canonical complete layout."""

    candidate_counts = {item.id: _candidate_count(scenario, item) for item in scenario.items}
    required = tuple(item for item in scenario.items if item.required)
    optional = tuple(
        sorted((item for item in scenario.items if not item.required), key=lambda x: x.id)
    )
    budget = _SearchBudget(scenario.case.max_states)

    for selected_optional in _optional_selections(optional):
        selected = (*required, *selected_optional)
        try:
            placements = _find_placement(scenario, selected, candidate_counts, budget)
        except _BudgetExhausted:
            return SolveResult(
                status=SolveStatus.SEARCH_EXHAUSTED,
                placements=(),
                explored_states=budget.explored,
                selected_optional_ids=(),
                selected_priority=0,
                explanation=(
                    f"search reached max_states={scenario.case.max_states} before "
                    "selection feasibility was proven"
                ),
            )
        if placements is not None:
            optional_ids = tuple(sorted(item.id for item in selected_optional))
            priority = sum(item.priority for item in selected_optional)
            return SolveResult(
                status=SolveStatus.OPTIMAL,
                placements=tuple(sorted(placements, key=lambda shape: shape.item_id)),
                explored_states=budget.explored,
                selected_optional_ids=optional_ids,
                selected_priority=priority,
                explanation=(
                    "all required items placed; optional selection is optimal by "
                    "priority, count, and ID tie-break on the declared grid"
                ),
            )

    return SolveResult(
        status=SolveStatus.INFEASIBLE,
        placements=(),
        explored_states=budget.explored,
        selected_optional_ids=(),
        selected_priority=0,
        explanation="no complete placement exists for every required item on the declared grid",
    )


def _optional_selections(optional: tuple[ItemSpec, ...]) -> tuple[tuple[ItemSpec, ...], ...]:
    selections = [
        selection
        for count in range(len(optional) + 1)
        for selection in combinations(optional, count)
    ]
    selections.sort(
        key=lambda selection: (
            -sum(item.priority for item in selection),
            -len(selection),
            tuple(item.id for item in selection),
        )
    )
    return tuple(selections)


def _find_placement(
    scenario: Scenario,
    selected: tuple[ItemSpec, ...],
    candidate_counts: dict[str, int],
    budget: _SearchBudget,
) -> tuple[PlacedShape, ...] | None:
    if any(candidate_counts[item.id] == 0 for item in selected):
        return None
    ordered = tuple(
        sorted(
            selected,
            key=lambda item: (
                candidate_counts[item.id],
                -_item_area(item),
                item.id,
            ),
        )
    )
    placed: list[PlacedShape] = []

    def search(index: int) -> tuple[PlacedShape, ...] | None:
        if index == len(ordered):
            return tuple(placed)
        item = ordered[index]
        for candidate in _candidates(scenario, item):
            budget.consume()
            if all(
                shapes_clear(candidate, existing, scenario.case.minimum_web_mm)
                for existing in placed
            ):
                placed.append(candidate)
                result = search(index + 1)
                if result is not None:
                    return result
                placed.pop()
        return None

    return search(0)


def _candidate_count(scenario: Scenario, item: ItemSpec) -> int:
    return sum(
        _grid_count(scenario.case.edge_margin_mm, max_x, scenario.case.grid_step_mm)
        * _grid_count(scenario.case.edge_margin_mm, max_y, scenario.case.grid_step_mm)
        for _, max_x, max_y in _candidate_limits(scenario, item)
    )


def _candidate_limits(
    scenario: Scenario, item: ItemSpec
) -> tuple[tuple[bool, Decimal, Decimal], ...]:
    case = scenario.case
    limits = []
    for rotated in _rotations(item):
        shape = place_item(item, case.edge_margin_mm, case.edge_margin_mm, rotated=rotated)
        left, top, right, bottom = bounds(shape)
        limits.append(
            (
                rotated,
                case.width_mm - case.edge_margin_mm - (right - left),
                case.height_mm - case.edge_margin_mm - (bottom - top),
            )
        )
    return tuple(limits)


def _candidates(scenario: Scenario, item: ItemSpec) -> Iterator[PlacedShape]:
    case = scenario.case
    limits = _candidate_limits(scenario, item)
    furthest_x = max(max_x for _, max_x, _ in limits)
    furthest_y = max(max_y for _, _, max_y in limits)
    for y_mm in _grid(case.edge_margin_mm, furthest_y, case.grid_step_mm):
        for x_mm in _grid(case.edge_margin_mm, furthest_x, case.grid_step_mm):
            for rotated, max_x, max_y in limits:
                if x_mm <= max_x and y_mm <= max_y:
                    yield place_item(item, x_mm, y_mm, rotated=rotated)


def _rotations(item: ItemSpec) -> tuple[bool, ...]:
    if isinstance(item.shape, RectangleSpec) and item.shape.allow_rotate:
        return (False, True)
    return (False,)


def _grid_count(start: Decimal, stop: Decimal, step: Decimal) -> int:
    if stop < start:
        return 0
    return int((stop - start) // step) + 1


def _grid(start: Decimal, stop: Decimal, step: Decimal) -> Iterator[Decimal]:
    value = start
    while value <= stop:
        yield value
        value += step


def _item_area(item: ItemSpec) -> Decimal:
    candidate = place_item(item, Decimal(0), Decimal(0), rotated=False)
    left, top, right, bottom = bounds(candidate)
    return (right - left) * (bottom - top)
