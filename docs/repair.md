# Repair guide

FoamFit errors identify one of four different actions. Preserve that distinction
instead of treating every failure as “make the case bigger.”

## Exit 2: invalid boundary

Read the field path in the error. Fix malformed JSON, unknown/missing fields,
invalid types or ranges, an impossible cut depth, an unreadable path, or an
already existing output directory. `foamfit validate scenario.json` checks this
contract without running the solver.

FoamFit never overwrites a destination. Move or remove an old output yourself,
or choose a new `--out` path.

## Exit 1: infeasible

The bounded finite search completed and proved that every required item cannot
be placed under the declared case, grid, margin, clearance, web, and rotation
constraints. Check measurements first. Then deliberately change one real
constraint, remove/reclassify an item, or enable a physically valid rectangle
rotation.

Do not reduce a safety-relevant margin merely to obtain a green result.

## Exit 1: search exhausted

The state budget ended before proof. This is not an infeasibility result.
Increase `max_states` up to 2,000,000, use a coarser grid, or simplify the
optional set. The chosen grid remains part of the meaning of “optimal.”

## Exit 1: verification failed

Keep the original scenario and regenerate into a new directory. A receipt can
fail because coordinates, items, objective data, scenario values, or the
canonical solver result differ. Manual edits to `plan.json` are not a repair;
edit the scenario, plan again, and transfer the newly verified SVG.

## Unexpected traceback

Unexpected implementation errors are intentionally visible. Re-run with the
smallest non-sensitive scenario that reproduces the problem, record the
command, Python version, operating system, and traceback, then open a GitHub
issue. Remove private labels or measurements before posting.
