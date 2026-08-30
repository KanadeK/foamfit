"""Command-line boundary for FoamFit user flows."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from foamfit import __version__
from foamfit.errors import OutputError, ReceiptReadError, ScenarioError, VerificationError
from foamfit.model import load_scenario
from foamfit.reports import write_plan
from foamfit.solver import SolveStatus, solve
from foamfit.verify import verify_plan


def main(argv: Sequence[str] | None = None) -> int:
    """Run a command and return the documented process exit code."""

    parser = _parser()
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "version":
            print(f"foamfit {__version__}")
            return 0

        scenario = load_scenario(arguments.scenario)
        if arguments.command == "validate":
            print(f"valid: {scenario.name} ({len(scenario.items)} items)")
            return 0
        if arguments.command == "plan":
            result = solve(scenario)
            if result.status is not SolveStatus.OPTIMAL:
                print(f"{result.status.value}: {result.explanation}", file=sys.stderr)
                return 1
            write_plan(scenario, result, arguments.out)
            print(
                f"planned: {len(result.placements)} cutouts -> {arguments.out} "
                f"({result.explored_states} states)"
            )
            return 0

        result = verify_plan(scenario, arguments.receipt)
        print(
            f"verified: canonical plan with {len(result.placements)} cutouts "
            f"({result.explored_states} states)"
        )
        return 0
    except (ScenarioError, OutputError, ReceiptReadError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except VerificationError as error:
        print(f"verification failed: {error}", file=sys.stderr)
        return 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="foamfit",
        description="Plan exact-grid protective foam cutouts from measured JSON inputs.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("version", help="print the installed version")

    validate = commands.add_parser("validate", help="validate a scenario without solving it")
    validate.add_argument("scenario", type=Path)

    plan = commands.add_parser("plan", help="solve a scenario and publish five plan artifacts")
    plan.add_argument("scenario", type=Path)
    plan.add_argument("--out", type=Path, required=True, help="new output directory")

    verify = commands.add_parser("verify", help="recompute and verify a saved plan receipt")
    verify.add_argument("scenario", type=Path)
    verify.add_argument("receipt", type=Path)
    return parser
