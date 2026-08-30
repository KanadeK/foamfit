from __future__ import annotations

import json
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

import pytest

from foamfit.errors import ScenarioError
from foamfit.model import CircleSpec, RectangleSpec, load_scenario, parse_scenario


def test_package_exposes_release_version() -> None:
    import foamfit

    assert foamfit.__version__ == "0.1.0"


def valid_scenario_data() -> dict[str, object]:
    return {
        "schema_version": 1,
        "name": "Field recorder kit",
        "case": {
            "width_mm": 400,
            "height_mm": 300,
            "foam_depth_mm": 60,
            "edge_margin_mm": 15,
            "minimum_web_mm": 12,
            "minimum_floor_mm": 10,
            "grid_step_mm": 5,
            "max_states": 100_000,
        },
        "items": [
            {
                "id": "recorder",
                "label": "Field recorder & bag",
                "required": True,
                "priority": 0,
                "cut_depth_mm": 40,
                "clearance_mm": 3,
                "shape": {
                    "kind": "rectangle",
                    "width_mm": 160,
                    "height_mm": 110,
                    "allow_rotate": True,
                },
            },
            {
                "id": "mic-a",
                "label": "Pencil mic A",
                "required": False,
                "priority": 8,
                "cut_depth_mm": 35,
                "clearance_mm": "2.5",
                "shape": {"kind": "circle", "diameter_mm": 38},
            },
        ],
    }


def test_parse_scenario_creates_typed_decimal_model() -> None:
    scenario = parse_scenario(valid_scenario_data())

    assert scenario.name == "Field recorder kit"
    assert scenario.case.width_mm == Decimal("400")
    assert scenario.case.max_states == 100_000
    assert isinstance(scenario.items[0].shape, RectangleSpec)
    assert scenario.items[0].shape.allow_rotate is True
    assert isinstance(scenario.items[1].shape, CircleSpec)
    assert scenario.items[1].clearance_mm == Decimal("2.5")


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda data: data.update({"surprise": 1}), "root.surprise: unknown field"),
        (
            lambda data: data["case"].update({"units": "mm"}),
            "case.units: unknown field",
        ),
        (
            lambda data: data["items"][0].update({"x_mm": 1}),
            "items[0].x_mm: unknown field",
        ),
        (
            lambda data: data["items"][0]["shape"].update({"radius_mm": 5}),
            "items[0].shape.radius_mm: unknown field",
        ),
    ],
)
def test_unknown_fields_fail_with_exact_path(
    mutate: Callable[[dict[str, object]], None], message: str
) -> None:
    data = valid_scenario_data()
    mutate(data)

    with pytest.raises(ScenarioError, match=message.replace("[", r"\[").replace("]", r"\]")):
        parse_scenario(data)


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("case", "width_mm"), True, "case.width_mm: expected a finite number"),
        (("case", "width_mm"), 10_001, "case.width_mm: must be at most 10000"),
        (("case", "grid_step_mm"), 0, "case.grid_step_mm: must be at least 0.1"),
        (("case", "grid_step_mm"), "0.01", "case.grid_step_mm: must be at least 0.1"),
        (("case", "max_states"), 2.5, "case.max_states: expected an integer"),
        (("items", 0, "priority"), -1, "items[0].priority: must be at least 0"),
        (("items", 0, "required"), 1, "items[0].required: expected a boolean"),
        (("items", 0, "cut_depth_mm"), "NaN", "items[0].cut_depth_mm: expected a finite number"),
    ],
)
def test_numeric_and_boolean_boundaries_fail_at_the_source_path(
    path: tuple[object, ...], value: object, message: str
) -> None:
    data = _replace(valid_scenario_data(), path, value)

    with pytest.raises(ScenarioError, match=message.replace("[", r"\[").replace("]", r"\]")):
        parse_scenario(data)


def _replace(data: dict[str, object], path: tuple[object, ...], value: object) -> dict[str, object]:
    target: object = data
    for part in path[:-1]:
        target = target[part]  # type: ignore[index]
    target[path[-1]] = value  # type: ignore[index]
    return data


def test_duplicate_item_ids_are_rejected() -> None:
    data = valid_scenario_data()
    items = data["items"]
    assert isinstance(items, list)
    duplicate = dict(items[1])
    duplicate["id"] = "recorder"
    items.append(duplicate)

    with pytest.raises(ScenarioError, match=r"items\[2\].id: duplicate id 'recorder'"):
        parse_scenario(data)


def test_cut_depth_must_preserve_declared_floor() -> None:
    data = valid_scenario_data()
    _replace(data, ("items", 0, "cut_depth_mm"), 55)

    with pytest.raises(
        ScenarioError,
        match=r"items\[0\].cut_depth_mm: leaves 5 mm of foam; minimum_floor_mm is 10 mm",
    ):
        parse_scenario(data)


def test_shape_specific_fields_are_required() -> None:
    data = valid_scenario_data()
    _replace(data, ("items", 1, "shape"), {"kind": "circle"})

    with pytest.raises(
        ScenarioError, match=r"items\[1\].shape.diameter_mm: missing required field"
    ):
        parse_scenario(data)


def test_item_id_has_a_portable_contract() -> None:
    data = valid_scenario_data()
    _replace(data, ("items", 0, "id"), "bad id / path")

    with pytest.raises(ScenarioError, match=r"items\[0\].id: expected"):
        parse_scenario(data)


def test_scenario_requires_at_least_one_and_at_most_twelve_items() -> None:
    empty = valid_scenario_data()
    empty["items"] = []
    with pytest.raises(ScenarioError, match="items: expected between 1 and 12 items"):
        parse_scenario(empty)

    crowded = valid_scenario_data()
    base = crowded["items"]
    assert isinstance(base, list)
    template = dict(base[1])
    crowded["items"] = [{**template, "id": f"item-{index}"} for index in range(13)]
    with pytest.raises(ScenarioError, match="items: expected between 1 and 12 items"):
        parse_scenario(crowded)


def test_schema_version_is_explicit() -> None:
    data = valid_scenario_data()
    data["schema_version"] = 2

    with pytest.raises(ScenarioError, match="schema_version: expected 1"):
        parse_scenario(data)


def test_load_scenario_reports_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text("{", encoding="utf-8")

    with pytest.raises(ScenarioError, match="invalid JSON"):
        load_scenario(path)


def test_load_scenario_enforces_one_mebibyte_boundary(tmp_path: Path) -> None:
    path = tmp_path / "huge.json"
    path.write_text(json.dumps({"padding": "x" * (1024 * 1024)}), encoding="utf-8")

    with pytest.raises(ScenarioError, match="input exceeds 1048576 bytes"):
        load_scenario(path)
