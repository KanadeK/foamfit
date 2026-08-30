from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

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


def test_version_and_validate_commands() -> None:
    version = run_cli("version")
    valid = run_cli("validate", str(EXAMPLES / "field-recorder-kit.json"))

    assert version.returncode == 0
    assert version.stdout == "foamfit 0.1.0\n"
    assert valid.returncode == 0
    assert "valid: Field recorder kit (4 items)" in valid.stdout


def test_invalid_scenario_returns_boundary_exit() -> None:
    result = run_cli("validate", str(EXAMPLES / "invalid-depth.json"))

    assert result.returncode == 2
    assert "cut_depth_mm" in result.stderr


def test_plan_and_verify_complete_user_flow(tmp_path: Path) -> None:
    output = tmp_path / "demo"
    planned = run_cli("plan", str(EXAMPLES / "field-recorder-kit.json"), "--out", str(output))
    verified = run_cli(
        "verify",
        str(EXAMPLES / "field-recorder-kit.json"),
        str(output / "plan.json"),
    )

    assert planned.returncode == 0, planned.stderr
    assert {path.name for path in output.iterdir()} == set(ARTIFACT_NAMES)
    assert "planned: 4 cutouts" in planned.stdout
    assert verified.returncode == 0, verified.stderr
    assert "verified: canonical plan" in verified.stdout

    receipt = json.loads((output / "plan.json").read_text(encoding="utf-8"))
    receipt["placements"][0]["x_mm"] = "999"
    (output / "plan.json").write_text(json.dumps(receipt), encoding="utf-8")
    rejected = run_cli(
        "verify",
        str(EXAMPLES / "field-recorder-kit.json"),
        str(output / "plan.json"),
    )
    assert rejected.returncode == 1
    assert "differs from" in rejected.stderr


def test_infeasible_and_exhausted_plans_leave_no_output(tmp_path: Path) -> None:
    infeasible_output = tmp_path / "infeasible"
    exhausted_output = tmp_path / "exhausted"

    infeasible = run_cli(
        "plan", str(EXAMPLES / "infeasible-case.json"), "--out", str(infeasible_output)
    )
    exhausted = run_cli(
        "plan", str(EXAMPLES / "search-exhausted.json"), "--out", str(exhausted_output)
    )

    assert infeasible.returncode == 1
    assert "infeasible:" in infeasible.stderr
    assert not infeasible_output.exists()
    assert exhausted.returncode == 1
    assert "search_exhausted:" in exhausted.stderr
    assert not exhausted_output.exists()


def test_existing_output_is_not_modified(tmp_path: Path) -> None:
    output = tmp_path / "owner-data"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("keep", encoding="utf-8")

    result = run_cli("plan", str(EXAMPLES / "field-recorder-kit.json"), "--out", str(output))

    assert result.returncode == 2
    assert "already exists" in result.stderr
    assert marker.read_text(encoding="utf-8") == "keep"
