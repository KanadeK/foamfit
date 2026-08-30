"""Verification of a saved receipt against a freshly solved scenario."""

from __future__ import annotations

import json
from pathlib import Path

from foamfit.errors import ReceiptReadError, VerificationError
from foamfit.model import MAX_INPUT_BYTES, Scenario
from foamfit.reports import plan_receipt
from foamfit.solver import SolveResult, SolveStatus, solve


def verify_plan(scenario: Scenario, receipt_path: Path) -> SolveResult:
    """Require exact agreement with the scenario's recomputed canonical plan."""

    try:
        size = receipt_path.stat().st_size
        text = receipt_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise ReceiptReadError(f"{receipt_path}: cannot read UTF-8 receipt: {error}") from error
    if size > MAX_INPUT_BYTES:
        raise VerificationError(f"{receipt_path}: receipt exceeds {MAX_INPUT_BYTES} bytes")
    try:
        actual = json.loads(text)
    except json.JSONDecodeError as error:
        raise VerificationError(
            f"{receipt_path}: invalid JSON at line {error.lineno}, column {error.colno}"
        ) from error

    result = solve(scenario)
    if result.status is not SolveStatus.OPTIMAL:
        raise VerificationError(
            f"scenario does not have an optimal plan: solver returned {result.status.value}"
        )
    if actual != plan_receipt(scenario, result):
        raise VerificationError("receipt differs from the scenario's canonical plan")
    return result
