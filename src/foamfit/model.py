"""Strict external scenario parsing and validated domain models."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from foamfit.errors import ScenarioError

MAX_INPUT_BYTES = 1024 * 1024
MAX_ITEMS = 12
MAX_STATES = 2_000_000
ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")


@dataclass(frozen=True, slots=True)
class RectangleSpec:
    width_mm: Decimal
    height_mm: Decimal
    allow_rotate: bool


@dataclass(frozen=True, slots=True)
class CircleSpec:
    diameter_mm: Decimal


ShapeSpec = RectangleSpec | CircleSpec


@dataclass(frozen=True, slots=True)
class CaseSpec:
    width_mm: Decimal
    height_mm: Decimal
    foam_depth_mm: Decimal
    edge_margin_mm: Decimal
    minimum_web_mm: Decimal
    minimum_floor_mm: Decimal
    grid_step_mm: Decimal
    max_states: int


@dataclass(frozen=True, slots=True)
class ItemSpec:
    id: str
    label: str
    required: bool
    priority: int
    cut_depth_mm: Decimal
    clearance_mm: Decimal
    shape: ShapeSpec


@dataclass(frozen=True, slots=True)
class Scenario:
    schema_version: int
    name: str
    case: CaseSpec
    items: tuple[ItemSpec, ...]


def load_scenario(path: Path) -> Scenario:
    """Read a bounded UTF-8 JSON file and parse its public contract."""

    try:
        size = path.stat().st_size
    except OSError as error:
        raise ScenarioError(f"{path}: cannot read input: {error}") from error
    if size > MAX_INPUT_BYTES:
        raise ScenarioError(f"{path}: input exceeds {MAX_INPUT_BYTES} bytes")

    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise ScenarioError(f"{path}: cannot read UTF-8 input: {error}") from error
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as error:
        raise ScenarioError(
            f"{path}: invalid JSON at line {error.lineno}, column {error.colno}"
        ) from error
    return parse_scenario(raw)


def parse_scenario(raw: object) -> Scenario:
    """Validate untrusted decoded JSON and return the sole internal model."""

    root = _mapping(raw, "root")
    _keys(root, {"schema_version", "name", "case", "items"}, "root")

    schema_version = _integer(root["schema_version"], "schema_version")
    if schema_version != 1:
        raise ScenarioError("schema_version: expected 1")
    name = _string(root["name"], "name", maximum=120)
    case = _parse_case(root["case"])

    items_raw = root["items"]
    if not isinstance(items_raw, list):
        raise ScenarioError("items: expected an array")
    if not 1 <= len(items_raw) <= MAX_ITEMS:
        raise ScenarioError(f"items: expected between 1 and {MAX_ITEMS} items")

    items: list[ItemSpec] = []
    ids: set[str] = set()
    for index, item_raw in enumerate(items_raw):
        item = _parse_item(item_raw, index, case)
        if item.id in ids:
            raise ScenarioError(f"items[{index}].id: duplicate id '{item.id}'")
        ids.add(item.id)
        items.append(item)
    return Scenario(schema_version=schema_version, name=name, case=case, items=tuple(items))


def _parse_case(raw: object) -> CaseSpec:
    path = "case"
    data = _mapping(raw, path)
    fields = {
        "width_mm",
        "height_mm",
        "foam_depth_mm",
        "edge_margin_mm",
        "minimum_web_mm",
        "minimum_floor_mm",
        "grid_step_mm",
        "max_states",
    }
    _keys(data, fields, path)
    width = _bounded_decimal(
        data["width_mm"], f"{path}.width_mm", low=Decimal("0"), high=Decimal("10000")
    )
    height = _bounded_decimal(
        data["height_mm"], f"{path}.height_mm", low=Decimal("0"), high=Decimal("10000")
    )
    depth = _bounded_decimal(
        data["foam_depth_mm"], f"{path}.foam_depth_mm", low=Decimal("0"), high=Decimal("500")
    )
    edge = _bounded_decimal(
        data["edge_margin_mm"], f"{path}.edge_margin_mm", low=Decimal("0"), inclusive_low=True
    )
    web = _bounded_decimal(
        data["minimum_web_mm"], f"{path}.minimum_web_mm", low=Decimal("0"), inclusive_low=True
    )
    floor = _bounded_decimal(
        data["minimum_floor_mm"],
        f"{path}.minimum_floor_mm",
        low=Decimal("0"),
        inclusive_low=True,
    )
    grid = _bounded_decimal(
        data["grid_step_mm"],
        f"{path}.grid_step_mm",
        low=Decimal("0.1"),
        high=Decimal("50"),
        inclusive_low=True,
    )
    max_states = _integer(data["max_states"], f"{path}.max_states")
    if not 1 <= max_states <= MAX_STATES:
        raise ScenarioError(f"{path}.max_states: expected between 1 and {MAX_STATES}")
    if edge * 2 >= width or edge * 2 >= height:
        raise ScenarioError(f"{path}.edge_margin_mm: leaves no usable case interior")
    if floor >= depth:
        raise ScenarioError(f"{path}.minimum_floor_mm: must be less than foam_depth_mm")
    return CaseSpec(
        width_mm=width,
        height_mm=height,
        foam_depth_mm=depth,
        edge_margin_mm=edge,
        minimum_web_mm=web,
        minimum_floor_mm=floor,
        grid_step_mm=grid,
        max_states=max_states,
    )


def _parse_item(raw: object, index: int, case: CaseSpec) -> ItemSpec:
    path = f"items[{index}]"
    data = _mapping(raw, path)
    fields = {
        "id",
        "label",
        "required",
        "priority",
        "cut_depth_mm",
        "clearance_mm",
        "shape",
    }
    _keys(data, fields, path)
    item_id = _string(data["id"], f"{path}.id", maximum=64)
    if ID_PATTERN.fullmatch(item_id) is None:
        raise ScenarioError(
            f"{path}.id: expected 1-64 ASCII letters, digits, dots, underscores, or hyphens"
        )
    label = _string(data["label"], f"{path}.label", maximum=100)
    required = _boolean(data["required"], f"{path}.required")
    priority = _integer(data["priority"], f"{path}.priority")
    if not 0 <= priority <= 1000:
        raise ScenarioError(f"{path}.priority: must be at least 0 and at most 1000")
    cut_depth = _bounded_decimal(data["cut_depth_mm"], f"{path}.cut_depth_mm", low=Decimal("0"))
    remaining = case.foam_depth_mm - cut_depth
    if remaining < case.minimum_floor_mm:
        raise ScenarioError(
            f"{path}.cut_depth_mm: leaves {_decimal_text(remaining)} mm of foam; "
            f"minimum_floor_mm is {_decimal_text(case.minimum_floor_mm)} mm"
        )
    clearance = _bounded_decimal(
        data["clearance_mm"],
        f"{path}.clearance_mm",
        low=Decimal("0"),
        high=Decimal("100"),
        inclusive_low=True,
    )
    shape = _parse_shape(data["shape"], f"{path}.shape")
    return ItemSpec(
        id=item_id,
        label=label,
        required=required,
        priority=priority,
        cut_depth_mm=cut_depth,
        clearance_mm=clearance,
        shape=shape,
    )


def _parse_shape(raw: object, path: str) -> ShapeSpec:
    data = _mapping(raw, path)
    if "kind" not in data:
        raise ScenarioError(f"{path}.kind: missing required field")
    kind = _string(data["kind"], f"{path}.kind", maximum=20)
    if kind == "rectangle":
        _keys(data, {"kind", "width_mm", "height_mm", "allow_rotate"}, path)
        return RectangleSpec(
            width_mm=_bounded_decimal(
                data["width_mm"], f"{path}.width_mm", low=Decimal("0"), high=Decimal("2000")
            ),
            height_mm=_bounded_decimal(
                data["height_mm"], f"{path}.height_mm", low=Decimal("0"), high=Decimal("2000")
            ),
            allow_rotate=_boolean(data["allow_rotate"], f"{path}.allow_rotate"),
        )
    if kind == "circle":
        _keys(data, {"kind", "diameter_mm"}, path)
        return CircleSpec(
            diameter_mm=_bounded_decimal(
                data["diameter_mm"],
                f"{path}.diameter_mm",
                low=Decimal("0"),
                high=Decimal("2000"),
            )
        )
    raise ScenarioError(f"{path}.kind: expected 'rectangle' or 'circle'")


def _mapping(value: object, path: str) -> Mapping[str, object]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ScenarioError(f"{path}: expected an object with string keys")
    return value


def _keys(data: Mapping[str, object], expected: set[str], path: str) -> None:
    unknown = sorted(set(data) - expected)
    if unknown:
        raise ScenarioError(f"{path}.{unknown[0]}: unknown field")
    missing = sorted(expected - set(data))
    if missing:
        raise ScenarioError(f"{path}.{missing[0]}: missing required field")


def _string(value: object, path: str, *, maximum: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ScenarioError(f"{path}: expected a non-empty string")
    if len(value) > maximum:
        raise ScenarioError(f"{path}: must be at most {maximum} characters")
    return value


def _boolean(value: object, path: str) -> bool:
    if not isinstance(value, bool):
        raise ScenarioError(f"{path}: expected a boolean")
    return value


def _integer(value: object, path: str) -> int:
    if type(value) is not int:
        raise ScenarioError(f"{path}: expected an integer")
    return value


def _bounded_decimal(
    value: object,
    path: str,
    *,
    low: Decimal,
    high: Decimal | None = None,
    inclusive_low: bool = False,
) -> Decimal:
    number = _decimal(value, path)
    if number < low or (number == low and not inclusive_low):
        comparison = "at least" if inclusive_low else "greater than"
        raise ScenarioError(f"{path}: must be {comparison} {_decimal_text(low)}")
    if high is not None and number > high:
        raise ScenarioError(f"{path}: must be at most {_decimal_text(high)}")
    return number


def _decimal(value: object, path: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise ScenarioError(f"{path}: expected a finite number")
    try:
        number = Decimal(str(value))
    except InvalidOperation as error:
        raise ScenarioError(f"{path}: expected a finite number") from error
    if not number.is_finite():
        raise ScenarioError(f"{path}: expected a finite number")
    return number


def _decimal_text(value: Decimal) -> str:
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text
