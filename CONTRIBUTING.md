# Contributing to FoamFit

Thank you for improving FoamFit. The project favors small, evidence-backed
changes to its measured foam-planning contract.

## Before changing behavior

Open an issue for a new shape, objective, file format, compatibility promise,
or manufacturing integration. State the physical workflow, why existing fields
cannot express it, and what a verifiable success result would be. Photo tracing,
arbitrary polygons, DXF/CNC control, and protection certification are outside
the v0.1 scope.

Bug fixes should identify the failing scenario and root cause. Do not add a
fallback or second source of truth around a broken authority path.

## Setup and checks

Install [uv](https://docs.astral.sh/uv/), then run:

```console
uv sync --locked --all-groups
uv run pytest -q
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests
uv run coverage run -m pytest
uv run coverage report --fail-under=90
uv build
```

For release-equivalent verification, run:

```console
uv run python scripts/check.py
```

## Change expectations

- Add a failing focused test before changing logic or behavior.
- Preserve exact decimal arithmetic and deterministic ordering.
- Treat scenario JSON, saved receipts, paths, and report text as external input.
- Escape user-controlled labels in HTML, SVG, Markdown, and CSV as appropriate.
- Keep invalid, infeasible, exhausted, and unexpected failures distinct.
- Update the input/algorithm/repair documentation when its contract changes.
- Do not commit generated environments, caches, credentials, or private case
  measurements.

Use a focused commit message such as `fix: reject zero-web overlap`. A pull
request should explain the user-visible result, root cause, test evidence, and
any remaining limit.
