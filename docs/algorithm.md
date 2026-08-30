# Algorithm and proof limits

FoamFit solves the finite problem stated by the input. It does not discretize
silently and does not claim continuous-space optimality.

## Selection objective

Candidate optional sets are ordered by:

1. highest total optional priority;
2. highest optional item count;
3. lexicographically smallest tuple of optional IDs.

Every set also includes every required item. The first set with a complete
layout is therefore optimal under that declared objective. There is no spatial
compactness score in v0.1.

## Placement order

For one selected set, FoamFit counts in-bounds placements without storing them.
It places items by fewest candidates, then largest clearance-expanded
bounding-box area, then item ID. Candidate origins are generated lazily by
top-to-bottom `y`, left-to-right `x`, and unrotated before 90-degree rotation.
This keeps memory bounded independently of grid size; every generated search
attempt remains subject to `max_states`.

Depth-first search rejects candidates that overlap internally or leave less
than `minimum_web_mm` between boundaries. Edge margins and clearance-expanded
dimensions are checked before search.

The first complete layout under this order is the canonical layout for the
optimal selected set. Running the same version on the same scenario produces
the same receipt and artifacts.

## State budget

One state is one candidate-placement attempt. The single `max_states` budget is
shared across optional selections and backtracking. If it is reached before a
selection is proven feasible or infeasible, the result is `search_exhausted`.

To obtain stronger proof, increase `max_states`. To reduce search cost, increase
`grid_step_mm`, reduce optional items, or use tighter measured case dimensions.
These changes alter the stated problem and should be deliberate.

## Receipt verification

`foamfit verify SCENARIO PLAN_JSON` does not trust coordinates or objective
fields in the receipt. It reloads the original scenario, recomputes its
canonical result with the same bounded solver, creates the expected structured
receipt, and requires exact equality. Moved, missing, additional, reordered,
non-optimal, or otherwise altered plan data is rejected.

Verification demonstrates agreement with the software contract. It does not
verify physical measurements, printer scaling, foam composition, tool
orientation, or protection performance.
