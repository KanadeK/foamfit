# Implementation plan: FoamFit v0.1.0

## Overview

Deliver one complete path from strict measured JSON through deterministic
placement to printable and machine-verifiable artifacts, then publish the exact
tested state.

## Architecture decisions

- Validated dataclasses are the sole runtime truth; raw dictionaries stop at
  the parser boundary.
- Geometry is pure and independent from search, reporting, and CLI code.
- The solver reports `optimal`, `infeasible`, or `search_exhausted`; `optimal`
  applies to item selection on the declared grid, while placement is the first
  canonical complete layout. Exhaustion is never called impossibility.
- The output directory is assembled in a sibling temporary directory and
  renamed only after all files render successfully.
- `verify` recomputes validation, geometry, completeness, and ranking from the
  original scenario and saved receipt.

## Phases and dependency order

### Phase 1: Foundation and model

1. Package skeleton and test harness.
2. Strict parser and validated domain model.
3. Shape bounds and clearance geometry.

Checkpoint: focused model/geometry tests, formatting, and types pass.

### Phase 2: Complete planning slice

4. Deterministic bounded solver with oracle tests.
5. Receipt verifier and deterministic report renderers.
6. CLI commands and success/failure examples.

Checkpoint: all user flows work end to end with no partial failure output.

### Phase 3: Release closure

7. User docs, repair guide, CI, package and zipapp scripts.
8. Full quality gate and five-axis self-review.
9. Atomic commits, public repository, green CI, `v0.1.0` Release, published
   artifact verification, contributor audit, and Gmail notification.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Search explosion | High | Bounded dimensions/grid precision, lazy candidate generation, state limit, honest `search_exhausted`. |
| Floating-point boundary errors | High | Parse finite decimals and keep `Decimal` through geometry and reports. |
| SVG printed at the wrong scale | High | Physical `mm` width/height, viewBox parity, 100 mm ruler, explicit print-at-100% warning. |
| Partial reports look successful | High | Render in a temporary sibling and publish atomically only after every file succeeds. |
| Generic bin-packer duplication | Medium | Keep foam depth/floor/web/edge semantics, cut list, printable template, and verifier as one contract. |
| GitHub authorization failure | High | Finish local release gate, then use official `gh auth login` recovery or the authenticated GitHub connector where supported; never fabricate publication. |

## Open questions

None for v0.1.
