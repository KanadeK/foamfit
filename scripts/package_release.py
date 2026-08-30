"""Build the standalone zipapp, demo archive, and release checksums."""

from __future__ import annotations

import hashlib
import shutil
import zipapp
import zipfile
from pathlib import Path

from foamfit import __version__
from foamfit.model import load_scenario
from foamfit.reports import write_plan
from foamfit.solver import SolveStatus, solve

ROOT = Path(__file__).parents[1]
DIST = ROOT / "dist"
STAGING = ROOT / "build" / "release-package"


def main() -> None:
    wheel = DIST / f"foamfit-{__version__}-py3-none-any.whl"
    source = DIST / f"foamfit-{__version__}.tar.gz"
    missing = [path for path in (wheel, source) if not path.is_file()]
    if missing:
        names = ", ".join(path.name for path in missing)
        raise SystemExit(f"build wheel and sdist before packaging: missing {names}")

    if STAGING.exists():
        shutil.rmtree(STAGING)
    STAGING.mkdir(parents=True)

    zipapp_path = _build_zipapp()
    demo_path = _build_demo_archive()
    _write_checksums((wheel, source, zipapp_path, demo_path))
    print(f"release artifacts ready in {DIST}")


def _build_zipapp() -> Path:
    source = STAGING / "zipapp"
    shutil.copytree(
        ROOT / "src" / "foamfit",
        source / "foamfit",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    target = DIST / f"foamfit-{__version__}.pyz"
    zipapp.create_archive(
        source,
        target,
        interpreter="/usr/bin/env python3",
        main="foamfit.cli:main",
        compressed=True,
    )
    return target


def _build_demo_archive() -> Path:
    demo = STAGING / f"foamfit-{__version__}-demo"
    scenario_path = ROOT / "examples" / "field-recorder-kit.json"
    scenario = load_scenario(scenario_path)
    result = solve(scenario)
    if result.status is not SolveStatus.OPTIMAL:
        raise SystemExit(f"committed demo did not solve: {result.status.value}")
    demo.mkdir()
    shutil.copyfile(scenario_path, demo / scenario_path.name)
    write_plan(scenario, result, demo / "plan")
    (demo / "README.txt").write_text(
        "FoamFit generated demo\n\n"
        "Print plan/template.svg at 100% scale and verify its 100 mm ruler "
        "before cutting. This demo is not a protection certification.\n",
        encoding="utf-8",
        newline="\n",
    )

    target = DIST / f"foamfit-{__version__}-demo.zip"
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(file for file in demo.rglob("*") if file.is_file()):
            relative = path.relative_to(demo).as_posix()
            info = zipfile.ZipInfo(relative, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())
    return target


def _write_checksums(paths: tuple[Path, ...]) -> None:
    lines = []
    for path in sorted(paths, key=lambda candidate: candidate.name):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.name}")
    (DIST / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")


if __name__ == "__main__":
    main()
