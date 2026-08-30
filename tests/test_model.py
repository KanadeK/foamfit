from __future__ import annotations


def test_package_exposes_release_version() -> None:
    import foamfit

    assert foamfit.__version__ == "0.1.0"
