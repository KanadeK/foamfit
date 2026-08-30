from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from foamfit.cli import main
from foamfit.reports import ARTIFACT_NAMES

ROOT = Path(__file__).parents[1]
EXAMPLES = ROOT / "examples"


def run_cli(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "foamfit", *arguments],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_version_and_validate_commands(capsys: pytest.CaptureFixture[str]) -> None:
    version = run_cli("version")
    valid = main(["validate", str(EXAMPLES / "field-recorder-kit.json")])
    captured = capsys.readouterr()

    assert version.returncode == 0
    assert version.stdout == "foamfit 0.1.0\n"
    assert valid == 0
    assert "valid: Field recorder kit (4 items)" in captured.out


def test_invalid_scenario_returns_boundary_exit(capsys: pytest.CaptureFixture[str]) -> None:
    result = main(["validate", str(EXAMPLES / "invalid-depth.json")])
    captured = capsys.readouterr()

    assert result == 2
    assert "cut_depth_mm" in captured.err


def test_plan_and_verify_complete_user_flow(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "demo"
    planned = main(["plan", str(EXAMPLES / "field-recorder-kit.json"), "--out", str(output)])
    planned_output = capsys.readouterr()
    verified = main(
        [
            "verify",
            str(EXAMPLES / "field-recorder-kit.json"),
            str(output / "plan.json"),
        ]
    )
    verified_output = capsys.readouterr()

    assert planned == 0, planned_output.err
    assert {path.name for path in output.iterdir()} == set(ARTIFACT_NAMES)
    assert "planned: 4 cutouts" in planned_output.out
    assert verified == 0, verified_output.err
    assert "verified: canonical plan" in verified_output.out

    receipt = json.loads((output / "plan.json").read_text(encoding="utf-8"))
    receipt["placements"][0]["x_mm"] = "999"
    (output / "plan.json").write_text(json.dumps(receipt), encoding="utf-8")
    rejected = main(
        [
            "verify",
            str(EXAMPLES / "field-recorder-kit.json"),
            str(output / "plan.json"),
        ]
    )
    rejected_output = capsys.readouterr()
    assert rejected == 1
    assert "differs from" in rejected_output.err


def test_infeasible_and_exhausted_plans_leave_no_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    infeasible_output = tmp_path / "infeasible"
    exhausted_output = tmp_path / "exhausted"

    infeasible = main(
        ["plan", str(EXAMPLES / "infeasible-case.json"), "--out", str(infeasible_output)]
    )
    exhausted = main(
        ["plan", str(EXAMPLES / "search-exhausted.json"), "--out", str(exhausted_output)]
    )
    captured = capsys.readouterr()

    assert infeasible == 1
    assert "infeasible:" in captured.err
    assert not infeasible_output.exists()
    assert exhausted == 1
    assert "search_exhausted:" in captured.err
    assert not exhausted_output.exists()


def test_existing_output_is_not_modified(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "owner-data"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("keep", encoding="utf-8")

    result = main(["plan", str(EXAMPLES / "field-recorder-kit.json"), "--out", str(output)])
    captured = capsys.readouterr()

    assert result == 2
    assert "already exists" in captured.err
    assert marker.read_text(encoding="utf-8") == "keep"


def test_missing_receipt_is_a_file_boundary_exit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    result = main(
        [
            "verify",
            str(EXAMPLES / "field-recorder-kit.json"),
            str(tmp_path / "missing.json"),
        ]
    )

    assert result == 2
    assert "cannot read" in capsys.readouterr().err
