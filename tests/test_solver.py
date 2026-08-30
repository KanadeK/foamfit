from __future__ import annotations

from decimal import Decimal

from foamfit.geometry import PlacedRectangle
from foamfit.model import CaseSpec, ItemSpec, RectangleSpec, Scenario
from foamfit.solver import SolveStatus, solve
from tests.oracle import brute_force_best_optional_ids


def d(value: int | str) -> Decimal:
    return Decimal(str(value))


def rect_item(
    item_id: str,
    *,
    width: int,
    height: int,
    required: bool,
    priority: int = 0,
    rotate: bool = False,
) -> ItemSpec:
    return ItemSpec(
        id=item_id,
        label=item_id.upper(),
        required=required,
        priority=priority,
        cut_depth_mm=d(20),
        clearance_mm=d(0),
        shape=RectangleSpec(d(width), d(height), rotate),
    )


def scenario(
    *items: ItemSpec,
    width: int = 60,
    height: int = 20,
    web: int = 0,
    step: int = 10,
    max_states: int = 100_000,
) -> Scenario:
    return Scenario(
        schema_version=1,
        name="Solver fixture",
        case=CaseSpec(
            width_mm=d(width),
            height_mm=d(height),
            foam_depth_mm=d(40),
            edge_margin_mm=d(0),
            minimum_web_mm=d(web),
            minimum_floor_mm=d(10),
            grid_step_mm=d(step),
            max_states=max_states,
        ),
        items=items,
    )


def test_solver_places_required_and_optional_items_deterministically() -> None:
    fixture = scenario(
        rect_item("required", width=20, height=20, required=True),
        rect_item("bonus", width=20, height=20, required=False, priority=5),
    )

    first = solve(fixture)
    second = solve(fixture)

    assert first.status is SolveStatus.OPTIMAL
    assert first == second
    assert first.selected_optional_ids == ("bonus",)
    assert tuple(shape.item_id for shape in first.placements) == ("bonus", "required")


def test_higher_optional_priority_wins_when_both_cannot_fit() -> None:
    fixture = scenario(
        rect_item("high", width=40, height=20, required=False, priority=10),
        rect_item("low", width=40, height=20, required=False, priority=3),
    )

    result = solve(fixture)

    assert result.status is SolveStatus.OPTIMAL
    assert result.selected_optional_ids == ("high",)
    assert result.selected_priority == 10


def test_optional_id_is_the_final_selection_tie_break() -> None:
    fixture = scenario(
        rect_item("alpha", width=40, height=20, required=False, priority=5),
        rect_item("beta", width=40, height=20, required=False, priority=5),
    )

    result = solve(fixture)

    assert result.selected_optional_ids == ("alpha",)


def test_solver_matches_independent_oracle_on_tiny_selection_problem() -> None:
    fixture = scenario(
        rect_item("base", width=20, height=20, required=True),
        rect_item("a", width=20, height=20, required=False, priority=2),
        rect_item("b", width=30, height=20, required=False, priority=3),
    )

    result = solve(fixture)

    assert result.status is SolveStatus.OPTIMAL
    assert result.selected_optional_ids == brute_force_best_optional_ids(fixture)


def test_oversized_required_item_is_proven_infeasible_without_states() -> None:
    fixture = scenario(rect_item("oversized", width=70, height=20, required=True))

    result = solve(fixture)

    assert result.status is SolveStatus.INFEASIBLE
    assert result.placements == ()
    assert result.explored_states == 0


def test_state_limit_is_not_relabelled_as_infeasible() -> None:
    fixture = scenario(
        rect_item("a", width=20, height=20, required=True),
        rect_item("b", width=20, height=20, required=True),
        max_states=1,
    )

    result = solve(fixture)

    assert result.status is SolveStatus.SEARCH_EXHAUSTED
    assert result.placements == ()
    assert result.explored_states == 1


def test_rotation_can_make_a_required_item_fit() -> None:
    fixture = scenario(
        rect_item("rotates", width=40, height=20, required=True, rotate=True),
        width=20,
        height=40,
    )

    result = solve(fixture)

    assert result.status is SolveStatus.OPTIMAL
    assert result.placements == (PlacedRectangle("rotates", d(0), d(0), d(20), d(40), 90),)


def test_minimum_web_is_enforced_during_search() -> None:
    fixture = scenario(
        rect_item("a", width=20, height=20, required=True),
        rect_item("b", width=20, height=20, required=True),
        width=45,
        web=10,
        step=5,
    )

    result = solve(fixture)

    assert result.status is SolveStatus.INFEASIBLE
