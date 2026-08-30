# FoamFit prior-art and project-gap record

Research date: 2026-08-30

## Question

Can a new open-source project provide a real, reviewable workflow for planning
measured equipment cutouts in layered protective foam without duplicating the
existing local portfolio or a mature GitHub project?

## Local portfolio audit

The workspace inventory and prior project memory were checked before choosing a
direction. The closest local projects solve different contracts:

| Project | Existing contract | Why FoamFit is different |
| --- | --- | --- |
| `wallwart` | Place bulky power adapters on outlet strips. | Electrical outlet anchors and watt limits, not foam cutouts or depth layers. |
| `dishloadout` | Assign dishes to declared dishwasher rack anchors. | Fixed appliance anchors, not free placement or printable manufacturing templates. |
| `corebox-plan` | Lay drill-core intervals into ordered physical rows. | Linear geological continuity, not two-dimensional shape clearance. |
| `spoolfit` | Assign sliced 3D-print jobs to filament spools. | Inventory assignment, not physical layout. |
| `cablemancer` | Validate multi-hop USB-C capability graphs. | Network path capacity, not geometry. |
| `rinseroute` | Partition garments into compatible wash loads. | Constraint partitioning, not spatial packing. |

The outer workspace contains many validators, preflight tools, exact planners,
and offline CLIs. FoamFit therefore must not be a generic "bin packer" with a
new name. Its useful contract is the complete foam-insert handoff: cutout
clearance, minimum foam web, edge margin, depth/floor checks, deterministic
placement, a 1:1 SVG template, a cut-depth list, and independent receipt
verification.

## Public search method

Queries used through background web and GitHub search:

- `flight case foam insert layout generator SVG`
- `kaizen foam tool organizer layout optimizer`
- `foam insert cut plan generator equipment case`
- `open source custom foam insert layout planner GitHub`
- exact-name searches for `FoamFit`, `FoamPlan`, `CaseFoam`, and `InsertForge`

Representative adjacent projects and discussions:

1. [FoamCut](https://github.com/Shkolik/Foamcut) is a FreeCAD workbench for
   creating motion paths and G-code for multi-axis hot-wire foam machines. It
   does not solve equipment cutout placement inside a protective case.
2. [gridfinity-layout-tool](https://github.com/andymai/gridfinity-layout-tool)
   plans modular drawer bins and generates printable Gridfinity parts. Its unit
   is a grid bin, not a foam layer with declared cut depth and residual floor.
3. [doublesharp/bin-packing](https://github.com/doublesharp/bin-packing) is a
   general 1D/2D/3D packing library. It is useful prior art for the search
   class, but does not provide the foam-specific input, evidence, templates, or
   verifier FoamFit requires.
4. A [toolbox discussion](https://www.reddit.com/r/toolboxmods/comments/kf5e9b/simple_way_to_organize_your_tools_with_foam_inserts/)
   describes the current photo-to-CAD-to-cutter workflow and demand for SVG/DXF
   output.
5. A [construction discussion](https://www.reddit.com/r/Construction/comments/13au96d/does_anyone_have_a_printable_template_for/)
   asks for printable case-specific foam templates and notes that reusable
   vectors are hard to find.

The exact `KanadeK/foamfit` URL returned 404 during the pre-creation check. The
search did find an unrelated `caseFOAM` OpenFOAM automation package, so that
name was rejected.

## Rejected directions

| Direction | Rejection reason |
| --- | --- |
| Warranty/receipt deadline vault | Several active offline-first and self-hosted projects already implement this end to end. |
| Home inventory PWA | Mature and recent repositories already cover offline inventory, labels, photos, backup, and insurance export. |
| GEDCOM consistency auditor | Existing browser tools and libraries already cover structural, chronology, duplicate, and citation checks. |
| USB-C path validator | Local `cablemancer` already implements the declarative multi-hop power/data/display contract. |
| Laundry load optimizer | Local `rinseroute` already implements exact, explainable garment-care load planning. |
| Compost blend calculator | Multiple live calculators already solve C:N and moisture blending; differentiation was too thin. |
| E-bike GPX range model | Active 2026 projects and community prototypes already model terrain-aware battery use and self-calibration. |
| Multicolor 3D-print purge analyzer | Slicers and several recent calculators already report purge waste; a standalone analyzer was not distinct enough. |

## Chosen gap and limits

FoamFit will be an offline Python CLI and library that searches a finite,
explicit millimetre grid. It supports measured rectangles and circles, 90-degree
rotation for rectangles, per-item clearance and cut depth, edge margins,
minimum webs, and minimum residual foam floor. It creates machine-readable and
printable evidence and can verify a saved plan against the original input.

It does not infer shapes from photographs, create arbitrary CAD toolpaths,
control a cutter, certify protection, or claim continuous-space optimality. A
successful plan is optimal only within the declared grid and bounded search.

## Star potential, honestly stated

The maker/tool-organization audience is visibly active, the output is visual,
and a zero-account workflow with a committed demo is easy to evaluate. Those
properties improve discoverability and shareability. They do not guarantee
stars; usefulness, maintenance, screenshots, release quality, and community
feedback determine the outcome after publication.
