from __future__ import annotations

import pytest

from foamfit.errors import ScenarioError
from foamfit.model import load_scenario
from foamfit.solver import SolveStatus, solve
from tests.test_cli import EXAMPLES


def test_passing_example_places_every_committed_item() -> None:
    scenario = load_scenario(EXAMPLES / "field-recorder-kit.json")

    result = solve(scenario)

    assert result.status is SolveStatus.OPTIMAL
    assert len(result.placements) == 4
    assert result.selected_optional_ids == ("battery-pouch", "headphones")


@pytest.mark.parametrize(
    ("name", "status"),
    [
        ("infeasible-case.json", SolveStatus.INFEASIBLE),
        ("search-exhausted.json", SolveStatus.SEARCH_EXHAUSTED),
    ],
)
def test_failure_examples_have_their_named_solver_status(name: str, status: SolveStatus) -> None:
    scenario = load_scenario(EXAMPLES / name)

    assert solve(scenario).status is status


def test_invalid_example_names_the_failed_measurement() -> None:
    with pytest.raises(ScenarioError, match="cut_depth_mm"):
        load_scenario(EXAMPLES / "invalid-depth.json")
