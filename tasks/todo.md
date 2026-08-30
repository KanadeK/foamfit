# FoamFit v0.1.0 task list

- [x] Task 1: Initialize package and behavior-first test harness
  - Acceptance: package version imports; focused test command runs.
  - Verify: `uv run pytest tests/test_model.py -q` begins red, then passes.
  - Files: `pyproject.toml`, `src/foamfit/__init__.py`, `tests/test_model.py`, `.gitignore`

- [x] Task 2: Parse and validate the complete scenario contract
  - Acceptance: valid dataclasses are produced; invalid types, ranges, IDs, shapes, depths, and limits fail with field paths.
  - Verify: `uv run pytest tests/test_model.py -q`
  - Files: `src/foamfit/model.py`, `src/foamfit/errors.py`, `tests/test_model.py`, `examples/invalid-depth.json`

- [x] Task 3: Implement shape bounds and minimum-web geometry
  - Acceptance: rectangle/rectangle, circle/circle, and mixed distances handle touching and boundary cases exactly.
  - Verify: `uv run pytest tests/test_geometry.py -q`
  - Files: `src/foamfit/geometry.py`, `tests/test_geometry.py`

- [x] Task 4: Implement deterministic bounded placement
  - Acceptance: required placement, optional ranking, rotations, infeasibility, exhaustion, and tie-breaks match a small independent oracle.
  - Verify: `uv run pytest tests/test_solver.py -q`
  - Files: `src/foamfit/solver.py`, `tests/test_solver.py`, `tests/oracle.py`

- [x] Task 5: Render and independently verify a plan receipt
  - Acceptance: five deterministic artifacts render; tampering and incomplete placements fail verification.
  - Verify: `uv run pytest tests/test_reports.py tests/test_verify.py -q`
  - Files: `src/foamfit/reports.py`, `src/foamfit/verify.py`, `tests/test_reports.py`, `tests/test_verify.py`

- [x] Task 6: Expose complete CLI flows and committed fixtures
  - Acceptance: validate/plan/verify/version have stable exits; valid, infeasible, invalid, and exhausted fixtures prove failure semantics and atomic output behavior.
  - Verify: `uv run pytest tests/test_cli.py tests/test_examples.py -q`
  - Files: `src/foamfit/cli.py`, `src/foamfit/__main__.py`, `tests/test_cli.py`, `tests/test_examples.py`, `examples/*.json`

- [ ] Task 7: Complete contributor and user documentation
  - Acceptance: README quick start, full input contract, algorithm limits, repair flow, contributing, security, changelog, and license are complete.
  - Verify: all documented commands are exercised by `scripts/check.py`.
  - Files: `README.md`, `docs/input-format.md`, `docs/algorithm.md`, `docs/repair.md`, `CONTRIBUTING.md`

- [ ] Task 8: Automate CI and release-equivalent packaging
  - Acceptance: cross-platform CI gates lint/types/tests/build; local check creates wheel, sdist, pyz, and demo archive and validates clean installs.
  - Verify: `uv run python scripts/check.py`
  - Files: `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `scripts/check.py`, `scripts/package_release.py`, `uv.lock`

- [ ] Task 9: Review and publish the exact tested commit
  - Acceptance: five-axis review has no required findings; exact paths are committed; author/contributor checks pass; public CI and v0.1.0 Release are green and verified; Gmail is sent only afterward.
  - Verify: public repository, workflow, release assets, installed artifact, and sent Gmail message all have recorded evidence.
  - Files: repository and release metadata only
