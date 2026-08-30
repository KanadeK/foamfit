from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path

import pytest

from foamfit.errors import OutputError
from foamfit.model import Scenario
from foamfit.reports import ARTIFACT_NAMES, plan_receipt, write_plan
from foamfit.solver import SolveResult, SolveStatus, solve
from tests.test_solver import rect_item, scenario


def report_fixture() -> tuple[Scenario, SolveResult]:
    fixture = scenario(
        replace(
            rect_item("recorder", width=20, height=20, required=True),
            label="Recorder <Main> & mic",
        ),
        rect_item("battery", width=20, height=20, required=False, priority=5),
        width=60,
        height=40,
    )
    result = solve(fixture)
    assert result.status is SolveStatus.OPTIMAL
    return fixture, result


def test_plan_receipt_uses_exact_decimal_strings_and_canonical_order() -> None:
    fixture, result = report_fixture()

    receipt = plan_receipt(fixture, result)

    assert receipt["schema_version"] == 1
    assert receipt["status"] == "optimal"
    assert receipt["scenario_name"] == "Solver fixture"
    assert receipt["objective"] == {
        "selected_optional_ids": ["battery"],
        "selected_priority": 5,
    }
    placements = receipt["placements"]
    assert isinstance(placements, list)
    assert [placement["item_id"] for placement in placements] == ["battery", "recorder"]
    assert all(isinstance(placement["x_mm"], str) for placement in placements)


def test_write_plan_emits_five_deterministic_escaped_artifacts(tmp_path: Path) -> None:
    fixture, result = report_fixture()
    first = tmp_path / "first"
    second = tmp_path / "second"

    written = write_plan(fixture, result, first)
    write_plan(fixture, result, second)

    assert tuple(path.name for path in written) == ARTIFACT_NAMES
    assert set(path.name for path in first.iterdir()) == set(ARTIFACT_NAMES)
    assert {path.name: path.read_bytes() for path in first.iterdir()} == {
        path.name: path.read_bytes() for path in second.iterdir()
    }
    assert json.loads((first / "plan.json").read_text(encoding="utf-8"))["status"] == "optimal"

    svg = (first / "template.svg").read_text(encoding="utf-8")
    assert 'width="120mm"' in svg
    assert 'data-length-mm="100"' in svg
    assert "Recorder &lt;Main&gt; &amp; mic" in svg
    assert "cut depth 20 mm" in svg
    html = (first / "report.html").read_text(encoding="utf-8")
    assert "<script" not in html.lower()
    assert "Recorder &lt;Main&gt; &amp; mic" in html
    markdown = (first / "plan.md").read_text(encoding="utf-8")
    assert "Recorder &lt;Main&gt; &amp; mic" in markdown
    assert "Recorder <Main> & mic" not in markdown


def test_write_plan_refuses_to_replace_an_existing_directory(tmp_path: Path) -> None:
    fixture, result = report_fixture()
    destination = tmp_path / "existing"
    destination.mkdir()
    marker = destination / "keep.txt"
    marker.write_text("owner data", encoding="utf-8")

    with pytest.raises(OutputError, match="already exists"):
        write_plan(fixture, result, destination)

    assert marker.read_text(encoding="utf-8") == "owner data"
    assert tuple(destination.iterdir()) == (marker,)


def test_write_plan_requires_an_optimal_result(tmp_path: Path) -> None:
    fixture = scenario(rect_item("too-wide", width=70, height=20, required=True))
    result = solve(fixture)

    with pytest.raises(ValueError, match="optimal"):
        write_plan(fixture, result, tmp_path / "plan")

    assert not (tmp_path / "plan").exists()


def test_csv_neutralizes_spreadsheet_formula_labels(tmp_path: Path) -> None:
    fixture = scenario(
        replace(
            rect_item("formula", width=20, height=20, required=True),
            label='=HYPERLINK("https://example.invalid","open")',
        )
    )
    result = solve(fixture)

    write_plan(fixture, result, tmp_path / "plan")
    with (tmp_path / "plan" / "cut-list.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))

    assert rows[0]["label"].startswith("'=HYPERLINK")
