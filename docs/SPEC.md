# Spec: FoamFit v0.1.0

## Assumptions

1. Users can measure a case and each desired cutout; photo tracing and CAD
   import are outside v0.1.
2. A finite millimetre grid is an honest and reproducible planning model for
   hand-cut or transferred templates.
3. Rectangles and circles cover a useful first release without pretending to
   support arbitrary silhouettes.
4. Python 3.11+ and a zero-runtime-dependency package provide the smallest
   portable implementation and allow a single-file `.pyz` release.
5. The user delegated product choice and end-to-end execution, so there are no
   unresolved product questions that should pause implementation.

## Objective

Build an offline planner for protective foam inserts. A user supplies a JSON
case profile and measured equipment cutouts. FoamFit validates the physical
contract, searches for the best placement on the declared grid, and either:

- creates a complete, independently verifiable plan with JSON, CSV, 1:1 SVG,
  Markdown, and script-free HTML outputs; or
- exits without a partial output directory and names whether the input is
  invalid, the layout is infeasible, or the bounded search was exhausted.

Primary users are photographers, field-recording crews, technicians,
makerspaces, and tool owners preparing replacement foam.

## Supported model

- One rectangular case interior per scenario.
- Case width and height up to 10,000 mm, total foam depth, edge margin, minimum
  web, minimum residual floor, grid step from 0.1 through 50 mm, and state limit.
- Required and optional items.
- Rectangle cutouts with optional 90-degree rotation.
- Circle cutouts.
- Per-item clearance, cut depth, priority, and label.
- Exact enumeration over the declared finite grid with deterministic ranking.
- Objective order: place every required item; maximize optional priority;
  maximize optional count; choose the lexicographically smallest optional ID
  set. For that optimal selection, emit the first complete layout under the
  documented item/origin/rotation order.

The model is not a protection or manufacturing certification. Dimensions and
material behavior remain the user's responsibility.

## Tech stack

- CPython 3.11+.
- Standard-library runtime only.
- `pytest`, `coverage`, `ruff`, `mypy`, and `build` as development tools.
- `hatchling` build backend.
- GitHub Actions on Windows, macOS, and Linux.

## Commands

```powershell
# Development environment
$env:UV_CACHE_DIR='D:\path\to\repo\.uv-cache'
uv sync --locked --all-groups

# Focused and full verification
uv run pytest tests/test_geometry.py -q
uv run pytest -q
uv run coverage run -m pytest
uv run coverage report --fail-under=90
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv build

# User flows
uv run foamfit validate examples/field-recorder-kit.json
uv run foamfit plan examples/field-recorder-kit.json --out build/demo
uv run foamfit verify examples/field-recorder-kit.json build/demo/plan.json
uv run python scripts/check.py
```

## Project structure

```text
src/foamfit/       package, geometry, solver, reporting, and CLI
tests/             unit and integration behavior tests
examples/          passing, infeasible, invalid, and search-exhausted fixtures
docs/              research, format, algorithm, repair, and generated demo
scripts/           release-equivalent check and artifact packaging
tasks/             implementation plan and live checklist
.github/workflows/ CI and release automation
```

## Code style

Use typed dataclasses for validated internal state, `Decimal` for parsed
measurements, small pure functions for geometry, and explicit exceptions only
at user-input boundaries.

```python
def shapes_clear(left: PlacedShape, right: PlacedShape, minimum_web_mm: Decimal) -> bool:
    return not _interiors_overlap(left, right) and shape_distance_mm(left, right) >= minimum_web_mm
```

Names describe domain concepts. Production code must not swallow unexpected
errors or use broad fallbacks. Reports escape all user-controlled text.

## Testing strategy

- Unit tests: numeric validation, rectangle/circle bounds, pairwise distances,
  rotations, ranking, and deterministic tie-breaks.
- Solver oracle tests: compare small scenarios with an independent brute-force
  enumeration.
- Integration tests: CLI exits, successful artifacts, infeasible/invalid/no
  partial writes, tampered receipt rejection, and installed `.pyz` execution.
- Example tests: every committed example has an asserted result.
- Coverage: at least 90% branch coverage over `src/foamfit`.

TDD is mandatory for each behavior: observe a failing focused test, implement
the minimum behavior, then run the focused and affected suites.

## Boundaries

- Always: validate external JSON strictly; limit input size, item count, and
  state count; escape reports; use atomic output-directory publication; run the
  release-equivalent gate before tagging.
- Ask first: widening public behavior beyond the v0.1 model, changing license,
  publishing to a package registry, or moving an existing public tag.
- Never: infer protection claims, control cutting hardware, upload user data,
  silently relax constraints, return a partial-looking successful plan, commit
  secrets, or maintain parallel authoritative implementations.

## Exit contract

| Exit | Meaning |
| ---: | --- |
| 0 | Input is valid, planning succeeded, or receipt verification succeeded. |
| 1 | Valid scenario is infeasible/search-exhausted, or receipt verification failed. |
| 2 | CLI usage, input schema, file, or output boundary is invalid. |

Unexpected implementation failures remain visible as ordinary process errors.

## Success criteria

1. The committed passing example places all required items and at least one
   optional item, then produces deterministic `plan.json`, `cut-list.csv`,
   `template.svg`, `plan.md`, and `report.html`.
2. The SVG declares physical millimetre dimensions, includes a 100 mm
   calibration ruler, and labels every cutout with cut depth.
3. The verifier rejects a moved placement, reduced margin, overlapping cutout,
   missing item, non-canonical layout, or altered objective result.
4. Infeasible, invalid, and state-limited examples return their documented
   exits and never leave a partial output directory.
5. Full tests, branch coverage >=90%, Ruff, strict mypy, package build, wheel
   install, `.pyz` execution, and example checks pass locally and in CI.
6. A public GitHub repository, green CI, annotated `v0.1.0` tag, GitHub Release
   with wheel/sdist/pyz/demo assets, contributor audit, and post-release install
   verification are complete before Gmail notification.

## Open questions

None for v0.1. Candidate future work such as arbitrary polygons, DXF, camera
tracing, or CNC output is explicitly not part of this release.
