# FoamFit

[![CI](https://github.com/KanadeK/foamfit/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/foamfit/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

FoamFit is an exact, offline planner for measured rectangular and circular
cutouts in protective foam. It turns one JSON scenario into a deterministic
layout, cut list, printable 1:1 SVG template, readable reports, and a receipt
that can be checked against the original measurements.

It is deliberately not a generic bin-packing wrapper. The contract includes
per-item clearance and cut depth, case-edge margins, minimum foam webs, minimum
residual floor, required/optional item ranking, bounded search, printable
calibration evidence, and strict plan verification.

## What you get

- Exact enumeration on an explicit millimetre grid, using decimal arithmetic.
- Rectangles with optional 90-degree rotation and circles.
- Required items plus deterministic optional priority and ID tie-breaks.
- Honest `optimal`, `infeasible`, and `search_exhausted` results.
- No runtime dependencies, accounts, network calls, telemetry, or uploads.
- Five deterministic artifacts: `plan.json`, `cut-list.csv`, `template.svg`,
  `plan.md`, and `report.html`.

FoamFit does not certify protection or material performance. Measure the real
case, confirm all depths, print at 100%, and verify the SVG's 100 mm ruler before
cutting.

## Quick start

Requires Python 3.11 or newer.

```console
git clone https://github.com/KanadeK/foamfit.git
cd foamfit
python -m pip install .

foamfit validate examples/field-recorder-kit.json
foamfit plan examples/field-recorder-kit.json --out build/demo
foamfit verify examples/field-recorder-kit.json build/demo/plan.json
```

The same commands work without installing the console script:

```console
python -m foamfit version
python -m foamfit plan examples/field-recorder-kit.json --out build/demo
```

FoamFit never overwrites an output directory. Choose a new path for every plan
or deliberately remove/move the old directory yourself.

## Minimal input

```json
{
  "schema_version": 1,
  "name": "Camera case",
  "case": {
    "width_mm": 300,
    "height_mm": 200,
    "foam_depth_mm": 60,
    "edge_margin_mm": 15,
    "minimum_web_mm": 10,
    "minimum_floor_mm": 20,
    "grid_step_mm": 5,
    "max_states": 200000
  },
  "items": [
    {
      "id": "camera",
      "label": "Camera body",
      "required": true,
      "priority": 0,
      "cut_depth_mm": 40,
      "clearance_mm": 4,
      "shape": {
        "kind": "rectangle",
        "width_mm": 140,
        "height_mm": 95,
        "allow_rotate": true
      }
    }
  ]
}
```

See [the complete input contract](docs/input-format.md), [algorithm and proof
limits](docs/algorithm.md), and [repair guide](docs/repair.md). The committed
[field-recorder example](examples/field-recorder-kit.json) demonstrates mixed
required/optional rectangle and circle cutouts.

## Result and exit contract

The solver first requires every required item, then maximizes optional priority,
then optional count, then chooses the lexicographically smallest optional ID
set. A successful plan is optimal for the declared finite grid—not for every
possible continuous-space placement.

| Exit | Meaning |
| ---: | --- |
| `0` | Validation, planning, or verification succeeded. |
| `1` | The valid scenario is infeasible/search-exhausted, or verification failed. |
| `2` | CLI use, input, file, or output boundary is invalid. |

An invalid, infeasible, or exhausted plan never leaves a partial target
directory. Unexpected implementation errors remain visible instead of being
silently converted into a plausible plan.

## Development

```console
uv sync --locked --all-groups
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests
uv run coverage run -m pytest
uv run coverage report --fail-under=90
uv build
```

Run the release-equivalent gate with `uv run python scripts/check.py`. See
[CONTRIBUTING.md](CONTRIBUTING.md) for scope and test expectations.

## Project evidence

- [Accepted v0.1 behavior contract](docs/SPEC.md)
- [Dated prior-art and project-gap record](docs/RESEARCH.md)
- [Finite-grid architecture decision](docs/decisions/0001-finite-grid-and-stdlib.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)

FoamFit is available under the [MIT License](LICENSE).
