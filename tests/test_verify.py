from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from foamfit.errors import ReceiptReadError, VerificationError
from foamfit.model import Scenario
from foamfit.reports import write_plan
from foamfit.solver import SolveStatus, solve
from foamfit.verify import verify_plan
from tests.test_solver import rect_item, scenario


def create_receipt(tmp_path: Path) -> tuple[Scenario, Path]:
    fixture = scenario(
        rect_item("base", width=20, height=20, required=True),
        rect_item("bonus", width=20, height=20, required=False, priority=4),
    )
    result = solve(fixture)
    assert result.status is SolveStatus.OPTIMAL
    output = tmp_path / "plan"
    write_plan(fixture, result, output)
    return fixture, output / "plan.json"


def test_verify_accepts_the_canonical_receipt(tmp_path: Path) -> None:
    fixture, receipt = create_receipt(tmp_path)

    verified = verify_plan(fixture, receipt)

    assert verified.selected_optional_ids == ("bonus",)


@pytest.mark.parametrize(
    ("mutate", "detail"),
    [
        (lambda data: data["placements"][0].__setitem__("x_mm", "10"), "differs"),
        (lambda data: data["placements"].pop(), "differs"),
        (lambda data: data["objective"].__setitem__("selected_priority", 999), "differs"),
        (lambda data: data.__setitem__("unexpected", True), "differs"),
    ],
)
def test_verify_rejects_tampered_or_noncanonical_receipts(
    tmp_path: Path,
    mutate: Callable[[dict[str, Any]], None],
    detail: str,
) -> None:
    fixture, receipt = create_receipt(tmp_path)
    data = json.loads(receipt.read_text(encoding="utf-8"))
    mutate(data)
    receipt.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(VerificationError, match=detail):
        verify_plan(fixture, receipt)


def test_verify_rejects_invalid_json(tmp_path: Path) -> None:
    fixture = scenario(rect_item("base", width=20, height=20, required=True))
    receipt = tmp_path / "plan.json"
    receipt.write_text("{", encoding="utf-8")

    with pytest.raises(VerificationError, match="invalid JSON"):
        verify_plan(fixture, receipt)


def test_verify_distinguishes_an_unreadable_receipt_boundary(tmp_path: Path) -> None:
    fixture = scenario(rect_item("base", width=20, height=20, required=True))

    with pytest.raises(ReceiptReadError, match="cannot read"):
        verify_plan(fixture, tmp_path / "missing.json")


def test_verify_rejects_a_scenario_without_an_optimal_plan(tmp_path: Path) -> None:
    fixture = scenario(rect_item("too-wide", width=70, height=20, required=True))
    receipt = tmp_path / "plan.json"
    receipt.write_text("{}", encoding="utf-8")

    with pytest.raises(VerificationError, match="does not have an optimal plan"):
        verify_plan(fixture, receipt)
