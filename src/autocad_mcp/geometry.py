# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""Geometry and unit helpers (feet-based drawing units by default)."""
from __future__ import annotations
import math
from typing import Iterable, Sequence

Point = tuple[float, float]

# Area units in square feet. 1 katha (Dhaka) = 720 sq ft; 1 decimal/shotangsho = 435.6 sq ft.
AREA_SQFT = {"sqft": 1.0, "sqm": 10.7639104, "katha": 720.0, "decimal": 435.6,
             "shotangsho": 435.6, "acre": 43560.0, "bigha": 14400.0}
LENGTH_FT = {"ft": 1.0, "inch": 1/12, "in": 1/12, "m": 3.280839895, "cm": 0.03280839895,
             "mm": 0.003280839895, "yd": 3.0}

def polygon_area(points: Sequence[Point]) -> float:
    pts = list(points)
    if len(pts) < 3:
        return 0.0
    return abs(sum(pts[i][0]*pts[(i+1) % len(pts)][1] - pts[(i+1) % len(pts)][0]*pts[i][1]
                   for i in range(len(pts)))) / 2.0

def polygon_perimeter(points: Sequence[Point], closed: bool = True) -> float:
    pts = list(points)
    if len(pts) < 2:
        return 0.0
    pairs = list(zip(pts, pts[1:]))
    if closed and len(pts) > 2:
        pairs.append((pts[-1], pts[0]))
    return sum(math.dist(a, b) for a, b in pairs)

def convert_unit(value: float, from_unit: str, to_unit: str) -> dict:
    f, t = from_unit.lower(), to_unit.lower()
    if f in LENGTH_FT and t in LENGTH_FT:
        result = value * LENGTH_FT[f] / LENGTH_FT[t]; kind = "length"
    elif f in AREA_SQFT and t in AREA_SQFT:
        result = value * AREA_SQFT[f] / AREA_SQFT[t]; kind = "area"
    else:
        raise ValueError(f"unsupported conversion {from_unit} -> {to_unit}; "
                         f"length={sorted(LENGTH_FT)} area={sorted(AREA_SQFT)}")
    return {"value": value, "from": f, "to": t, "result": round(result, 6), "kind": kind}

def staircase(floor_height_ft: float, riser_in: float = 7.0, tread_in: float = 10.0) -> dict:
    if floor_height_ft <= 0 or riser_in <= 0 or tread_in <= 0:
        raise ValueError("floor height, riser and tread must be positive")
    total_in = floor_height_ft * 12
    risers = max(1, round(total_in / riser_in))
    actual_riser = total_in / risers
    treads = risers - 1
    run_ft = treads * tread_in / 12
    angle = math.degrees(math.atan2(actual_riser, tread_in))
    warnings = []
    if not (4 <= actual_riser <= 7.75):
        warnings.append("riser outside comfortable 4-7.75 inch range")
    if tread_in < 10:
        warnings.append("tread below 10 inch recommended minimum")
    if not (30 <= angle <= 37):
        warnings.append("stair angle outside comfortable 30-37 degree range")
    return {"floor_height_ft": floor_height_ft, "risers": risers, "treads": treads,
            "actual_riser_in": round(actual_riser, 3), "tread_in": tread_in,
            "total_run_ft": round(run_ft, 3), "angle_deg": round(angle, 2),
            "headroom_note": "verify minimum 6 ft 8 in headroom on site", "warnings": warnings}

def bounds(points: Iterable[Point]) -> dict:
    pts = list(points)
    if not pts:
        return {"min_x": 0, "min_y": 0, "max_x": 0, "max_y": 0, "width": 0, "height": 0}
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return {"min_x": min(xs), "min_y": min(ys), "max_x": max(xs), "max_y": max(ys),
            "width": max(xs)-min(xs), "height": max(ys)-min(ys)}
