"""Deterministic, escaped plan artifacts and atomic directory publication."""

from __future__ import annotations

import csv
import html
import io
import json
import shutil
import tempfile
from decimal import Decimal
from pathlib import Path

from foamfit.errors import OutputError
from foamfit.geometry import PlacedRectangle, PlacedShape, bounds
from foamfit.model import ItemSpec, Scenario
from foamfit.solver import SolveResult, SolveStatus

ARTIFACT_NAMES = (
    "plan.json",
    "cut-list.csv",
    "template.svg",
    "plan.md",
    "report.html",
)


def plan_receipt(scenario: Scenario, result: SolveResult) -> dict[str, object]:
    """Create the canonical JSON-compatible receipt for an optimal result."""

    if result.status is not SolveStatus.OPTIMAL:
        raise ValueError("plan receipt requires an optimal solve result")
    items = {item.id: item for item in scenario.items}
    return {
        "schema_version": 1,
        "scenario_name": scenario.name,
        "status": result.status.value,
        "case": {
            "width_mm": _number(scenario.case.width_mm),
            "height_mm": _number(scenario.case.height_mm),
            "foam_depth_mm": _number(scenario.case.foam_depth_mm),
            "edge_margin_mm": _number(scenario.case.edge_margin_mm),
            "minimum_web_mm": _number(scenario.case.minimum_web_mm),
            "minimum_floor_mm": _number(scenario.case.minimum_floor_mm),
            "grid_step_mm": _number(scenario.case.grid_step_mm),
        },
        "objective": {
            "selected_optional_ids": list(result.selected_optional_ids),
            "selected_priority": result.selected_priority,
        },
        "search": {"explored_states": result.explored_states},
        "placements": [
            _placement_receipt(shape, items[shape.item_id]) for shape in result.placements
        ],
    }


def write_plan(scenario: Scenario, result: SolveResult, destination: Path) -> tuple[Path, ...]:
    """Render all artifacts and atomically publish a new output directory."""

    if result.status is not SolveStatus.OPTIMAL:
        raise ValueError("writing a plan requires an optimal solve result")
    if destination.exists():
        raise OutputError(f"output directory already exists: {destination}")

    receipt = plan_receipt(scenario, result)
    svg = _render_svg(scenario, result)
    artifacts = {
        "plan.json": json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        "cut-list.csv": _render_csv(scenario, result),
        "template.svg": svg,
        "plan.md": _render_markdown(scenario, result),
        "report.html": _render_html(scenario, result, svg),
    }

    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = Path(tempfile.mkdtemp(prefix=f".{destination.name}-", dir=destination.parent))
    except OSError as error:
        raise OutputError(f"cannot prepare output directory {destination}: {error}") from error

    try:
        for name in ARTIFACT_NAMES:
            (temporary / name).write_text(artifacts[name], encoding="utf-8", newline="\n")
        temporary.rename(destination)
    except OSError as error:
        if temporary.exists():
            shutil.rmtree(temporary)
        raise OutputError(f"cannot publish output directory {destination}: {error}") from error
    return tuple(destination / name for name in ARTIFACT_NAMES)


def _placement_receipt(shape: PlacedShape, item: ItemSpec) -> dict[str, object]:
    left, top, right, bottom = bounds(shape)
    return {
        "item_id": item.id,
        "label": item.label,
        "shape": "rectangle" if isinstance(shape, PlacedRectangle) else "circle",
        "x_mm": _number(left),
        "y_mm": _number(top),
        "width_mm": _number(right - left),
        "height_mm": _number(bottom - top),
        "rotation_deg": shape.rotation_deg if isinstance(shape, PlacedRectangle) else 0,
        "cut_depth_mm": _number(item.cut_depth_mm),
        "clearance_mm": _number(item.clearance_mm),
        "required": item.required,
        "priority": item.priority,
    }


def _render_csv(scenario: Scenario, result: SolveResult) -> str:
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    columns = (
        "item_id",
        "label",
        "shape",
        "x_mm",
        "y_mm",
        "width_mm",
        "height_mm",
        "rotation_deg",
        "cut_depth_mm",
        "clearance_mm",
    )
    writer.writerow(columns)
    items = {item.id: item for item in scenario.items}
    for shape in result.placements:
        receipt = _placement_receipt(shape, items[shape.item_id])
        receipt["label"] = _spreadsheet_text(items[shape.item_id].label)
        writer.writerow(tuple(receipt[column] for column in columns))
    return output.getvalue()


def _render_svg(scenario: Scenario, result: SolveResult) -> str:
    case = scenario.case
    page_width = max(case.width_mm + Decimal(20), Decimal(120))
    page_height = case.height_mm + Decimal(35)
    items = {item.id: item for item in scenario.items}
    drawings: list[str] = []
    for shape in result.placements:
        item = items[shape.item_id]
        label = html.escape(item.label, quote=True)
        depth = _number(item.cut_depth_mm)
        if isinstance(shape, PlacedRectangle):
            drawings.append(
                f'<rect x="{_number(shape.x_mm + 10)}" y="{_number(shape.y_mm + 10)}" '
                f'width="{_number(shape.width_mm)}" height="{_number(shape.height_mm)}" '
                'class="cutout" />'
            )
            text_x = shape.x_mm + Decimal(10) + shape.width_mm / 2
            text_y = shape.y_mm + Decimal(10) + shape.height_mm / 2
        else:
            drawings.append(
                f'<circle cx="{_number(shape.center_x_mm + 10)}" '
                f'cy="{_number(shape.center_y_mm + 10)}" r="{_number(shape.radius_mm)}" '
                'class="cutout" />'
            )
            text_x = shape.center_x_mm + Decimal(10)
            text_y = shape.center_y_mm + Decimal(10)
        drawings.append(
            f'<text x="{_number(text_x)}" y="{_number(text_y)}" class="label">'
            f"{label} · cut depth {depth} mm</text>"
        )
    drawing_text = "\n  ".join(drawings)
    ruler_y = case.height_mm + Decimal(25)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_number(page_width)}mm" '
        f'height="{_number(page_height)}mm" viewBox="0 0 {_number(page_width)} '
        f'{_number(page_height)}">\n'
        "  <style>.case{fill:none;stroke:#111;stroke-width:.5}.cutout{fill:none;stroke:#c22;"
        "stroke-width:.4}.label{font:3px sans-serif;text-anchor:middle;dominant-baseline:middle}"
        ".ruler{stroke:#111;stroke-width:.5}</style>\n"
        f'  <rect x="10" y="10" width="{_number(case.width_mm)}" '
        f'height="{_number(case.height_mm)}" class="case" />\n'
        f"  {drawing_text}\n"
        f'  <line x1="10" y1="{_number(ruler_y)}" x2="110" '
        f'y2="{_number(ruler_y)}" class="ruler" data-length-mm="100" />\n'
        f'  <text x="60" y="{_number(ruler_y + 5)}" class="label">100 mm calibration ruler</text>\n'
        "</svg>\n"
    )


def _render_markdown(scenario: Scenario, result: SolveResult) -> str:
    items = {item.id: item for item in scenario.items}
    rows = []
    for shape in result.placements:
        item = items[shape.item_id]
        left, top, right, bottom = bounds(shape)
        label = _markdown_text(item.label)
        rows.append(
            f"| `{item.id}` | {label} | {_number(left)} | {_number(top)} | "
            f"{_number(right - left)} x {_number(bottom - top)} | "
            f"{_number(item.cut_depth_mm)} |"
        )
    return (
        f"# {_markdown_text(scenario.name)}\n\n"
        f"Status: **optimal** · explored states: {result.explored_states} · "
        f"optional priority: {result.selected_priority}\n\n"
        "| ID | Label | X mm | Y mm | Planned size mm | Cut depth mm |\n"
        "| --- | --- | ---: | ---: | ---: | ---: |\n"
        + "\n".join(rows)
        + "\n\nPrint `template.svg` at 100% scale and confirm the 100 mm ruler before cutting.\n"
    )


def _render_html(scenario: Scenario, result: SolveResult, svg: str) -> str:
    title = html.escape(scenario.name, quote=True)
    embedded_svg = svg.split("\n", 1)[1]
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{title} · FoamFit plan</title>\n"
        "<style>body{font:16px system-ui;max-width:72rem;margin:2rem auto;padding:0 1rem}"
        "svg{max-width:100%;height:auto;border:1px solid #ddd}</style>\n</head>\n<body>\n"
        f"<h1>{title}</h1>\n<p>Canonical optimal plan; {result.explored_states} states explored. "
        "Print the SVG at 100% and verify its 100 mm ruler before cutting.</p>\n"
        f"{embedded_svg}</body>\n</html>\n"
    )


def _number(value: Decimal) -> str:
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _spreadsheet_text(value: str) -> str:
    return f"'{value}" if value.lstrip().startswith(("=", "+", "-", "@")) else value


def _markdown_text(value: str) -> str:
    text = html.escape(value.replace("\r", " ").replace("\n", " "), quote=False)
    for character in "\\`*_{}[]()#+-.!|":
        text = text.replace(character, f"\\{character}")
    return text
