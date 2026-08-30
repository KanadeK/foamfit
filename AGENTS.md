# FoamFit contributor context

## Product contract

FoamFit compiles user-measured rectangular/circular equipment cutouts into a
finite-grid foam insert plan and printable evidence. It never infers shapes,
controls hardware, or certifies protection.

## Stack and commands

- Python 3.11+; standard-library runtime.
- Sync: `uv sync --locked --all-groups`
- Test: `uv run pytest -q`
- Coverage: `uv run coverage run -m pytest && uv run coverage report --fail-under=90`
- Lint/format: `uv run ruff check .` and `uv run ruff format --check .`
- Types: `uv run mypy src tests`
- Release gate: `uv run python scripts/check.py`

## Conventions

- Raw JSON ends at `model.py`; internal code receives validated dataclasses.
- Keep geometry pure and use `Decimal` for all physical measurements.
- Report `search_exhausted` honestly; never relabel it as infeasible.
- Escape user text in every human-readable output.
- A failed plan must not leave a partial output directory.
- Add no runtime dependency without changing the spec first.

## Boundaries

- Never commit secrets, caches, environments, or build output.
- Never add photo/CAD/CNC behavior to v0.1.
- Run focused tests during TDD and the full gate before release.
