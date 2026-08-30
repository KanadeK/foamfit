# ADR 0001: Finite grid search and a standard-library runtime

Status: accepted

## Context

FoamFit must give an honest result for physical measurements without becoming
a CAD kernel or hiding heuristic failures. It must also be easy to run from a
GitHub Release on Windows, macOS, and Linux.

## Decision

Use a declared millimetre grid and bounded deterministic enumeration. A result
is selection-optimal only within that finite model: all required items, then
optional priority, count, and optional-ID tie-break. The spatial plan is the
first complete placement in a documented canonical order, not a claim of
minimum occupied area. Candidate counts are computed without materializing the
grid, and placements are generated lazily so `max_states` bounds real search
work before memory can scale with the grid. Use Python dataclasses, `Decimal`,
JSON, CSV, XML/SVG text generation, and `html` escaping from the standard
library. Development dependencies do not enter the installed runtime.

## Consequences

- Search completeness and state exhaustion have explicit meanings.
- Users choose precision versus runtime through `grid_step_mm` and
  `max_states`.
- v0.1 can ship as a wheel, source distribution, and single-file zipapp.
- Arbitrary contours and continuous-space optimality are not supported.
