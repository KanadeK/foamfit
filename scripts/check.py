"""Run the local release-equivalent quality and packaging gate."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from foamfit import __version__

ROOT = Path(__file__).parents[1]
CHECK = ROOT / "build" / "release-check"
DIST = ROOT / "dist"


def main() -> None:
    if CHECK.exists():
        shutil.rmtree(CHECK)
    if DIST.exists():
        shutil.rmtree(DIST)
    CHECK.mkdir(parents=True)

    _run("uv", "run", "--no-sync", "ruff", "format", "--check", ".")
    _run("uv", "run", "--no-sync", "ruff", "check", ".")
    _run("uv", "run", "--no-sync", "mypy", "src", "tests")
    _run(
        "uv",
        "run",
        "--no-sync",
        "coverage",
        "run",
        "-m",
        "pytest",
        "--basetemp",
        CHECK / "pytest-tmp",
        "-p",
        "no:cacheprovider",
    )
    _run("uv", "run", "--no-sync", "coverage", "report", "--fail-under=90")
    _run("uv", "build")
    _run(sys.executable, "scripts/package_release.py")

    wheel = DIST / f"foamfit-{__version__}-py3-none-any.whl"
    zipapp = DIST / f"foamfit-{__version__}.pyz"
    environment = CHECK / "wheel-venv"
    _run(sys.executable, "-m", "venv", str(environment))
    environment_python = (
        environment / "Scripts" / "python.exe"
        if sys.platform == "win32"
        else environment / "bin" / "python"
    )
    _run(
        environment_python,
        "-m",
        "pip",
        "install",
        "--no-index",
        "--no-deps",
        wheel,
    )
    _exercise(environment_python, "-m", "foamfit", output=CHECK / "wheel-demo")
    _exercise(Path(sys.executable), zipapp, output=CHECK / "zipapp-demo")
    print("release-equivalent check passed")


def _exercise(python: Path, *prefix: str | Path, output: Path) -> None:
    scenario = ROOT / "examples" / "field-recorder-kit.json"
    _run(python, *prefix, "version")
    _run(python, *prefix, "validate", scenario)
    _run(python, *prefix, "plan", scenario, "--out", output)
    _run(python, *prefix, "verify", scenario, output / "plan.json")


def _run(*command: str | Path) -> None:
    display = " ".join(str(part) for part in command)
    print(f"+ {display}", flush=True)
    subprocess.run(
        [str(part) for part in command],
        cwd=ROOT,
        check=True,
    )


if __name__ == "__main__":
    main()
