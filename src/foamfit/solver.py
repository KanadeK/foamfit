"""Deterministic exact item selection and canonical grid placement."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from itertools import combinations

from foamfit.geometry import (
    PlacedShape,
    bounds,
    inside_case,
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

    candidates = {item.id: _candidates(scenario, item) for item in scenario.items}
    required = tuple(item for item in scenario.items if item.required)
    optional = tuple(
        sorted((item for item in scenario.items if not item.required), key=lambda x: x.id)
    )
    budget = _SearchBudget(scenario.case.max_states)

    for selected_optional in _optional_selections(optional):
        selected = (*required, *selected_optional)
        try:
            placements = _find_placement(scenario, selected, candidates, budget)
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
    candidates: dict[str, tuple[PlacedShape, ...]],
    budget: _SearchBudget,
) -> tuple[PlacedShape, ...] | None:
    if any(not candidates[item.id] for item in selected):
        return None
    ordered = tuple(
        sorted(
            selected,
            key=lambda item: (
                len(candidates[item.id]),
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
        for candidate in candidates[item.id]:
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


def _candidates(scenario: Scenario, item: ItemSpec) -> tuple[PlacedShape, ...]:
    case = scenario.case
    rotations = (
        (False, True)
        if isinstance(item.shape, RectangleSpec) and item.shape.allow_rotate
        else (False,)
    )
    candidates: list[PlacedShape] = []
    seen: set[PlacedShape] = set()
    for y_mm in _grid(case.edge_margin_mm, case.height_mm, case.grid_step_mm):
        for x_mm in _grid(case.edge_margin_mm, case.width_mm, case.grid_step_mm):
            for rotated in rotations:
                placed = place_item(item, x_mm, y_mm, rotated=rotated)
                if inside_case(placed, case) and placed not in seen:
                    candidates.append(placed)
                    seen.add(placed)
    return tuple(candidates)


def _grid(start: Decimal, stop: Decimal, step: Decimal) -> tuple[Decimal, ...]:
    values: list[Decimal] = []
    value = start
    while value <= stop:
        values.append(value)
        value += step
    return tuple(values)


def _item_area(item: ItemSpec) -> Decimal:
    candidate = place_item(item, Decimal(0), Decimal(0), rotated=False)
    left, top, right, bottom = bounds(candidate)
    return (right - left) * (bottom - top)
