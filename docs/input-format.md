# Input format

FoamFit accepts one UTF-8 JSON object. Unknown and missing fields are errors;
values are never silently defaulted or coerced. The maximum input size is 1 MiB.

## Root object

| Field | Type | Rule |
| --- | --- | --- |
| `schema_version` | integer | Must be `1`. |
| `name` | string | Non-blank, at most 120 characters. |
| `case` | object | Exact case contract below. |
| `items` | array | Between 1 and 12 exact item objects. |

## Case object

All dimensions are millimetres. JSON numbers and numeric strings are accepted
and converted to exact decimal values.

| Field | Rule |
| --- | --- |
| `width_mm`, `height_mm` | Greater than zero and at most 10,000. |
| `foam_depth_mm` | Greater than zero and at most 500. |
| `edge_margin_mm` | At least zero; twice the margin must be less than both case dimensions. |
| `minimum_web_mm` | At least zero. Touching is allowed only when this is zero; internal overlap is never allowed. |
| `minimum_floor_mm` | At least zero and less than `foam_depth_mm`. |
| `grid_step_mm` | From 0.1 through 50. |
| `max_states` | Integer from 1 through 2,000,000. |

`max_states` bounds candidate attempts across the complete solve. Reaching it
returns `search_exhausted`; it is never reported as proof that the case is
infeasible.

## Item object

| Field | Rule |
| --- | --- |
| `id` | 1–64 ASCII letters, digits, dots, underscores, or hyphens; unique. |
| `label` | Non-blank, at most 100 characters. |
| `required` | JSON boolean. |
| `priority` | Integer from 0 through 1,000; used only for optional ranking. |
| `cut_depth_mm` | Greater than zero and must leave at least `minimum_floor_mm`. |
| `clearance_mm` | From 0 through 100; expands every side/radius of the planned cutout. |
| `shape` | Exact rectangle or circle object. |

Rectangle shape:

```json
{
  "kind": "rectangle",
  "width_mm": 120,
  "height_mm": 80,
  "allow_rotate": true
}
```

Width and height must be greater than zero and at most 2,000. Rotation, when
enabled, is exactly 90 degrees.

Circle shape:

```json
{
  "kind": "circle",
  "diameter_mm": 95
}
```

Diameter must be greater than zero and at most 2,000.

## Coordinates and clearance

The origin is the top-left inside corner of the case. Rectangle `x_mm`/`y_mm`
coordinates describe the top-left of the clearance-expanded cutout. Circle
candidates use the top-left of their clearance-expanded bounding box; receipts
also report that bounding-box origin and size.

Clearance is already included in every planned outline. Do not add it again
when transferring the SVG.
