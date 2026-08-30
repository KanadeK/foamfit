# Security policy

## Supported versions

Security fixes are provided for the latest released `0.1.x` version. Until a
newer release exists, use the newest artifact on the GitHub Releases page.

## Reporting a vulnerability

Use the repository's private **Report a vulnerability** form under the Security
tab. Do not open a public issue for an undisclosed vulnerability. Include the
affected version, operating system, smallest reproducer, impact, and any known
workaround. Remove private equipment labels and real case measurements.

If private reporting is unavailable, open a public issue that asks the
maintainer to enable it without including exploit details.

## Security boundary

FoamFit has no runtime dependencies and makes no network calls. It reads a
bounded local JSON scenario and, after a successful solve, writes a new local
output directory. Inputs, receipts, and report labels are untrusted boundaries.

FoamFit is planning software, not a protection, transport, cutting, or material
safety certification. A valid plan cannot establish that real measurements,
foam properties, print scaling, cut technique, or equipment protection are
safe.
