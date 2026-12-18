# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""MCP tool registry: session drawing + all tools."""
from __future__ import annotations
import copy
from .drawing import Drawing
from .dxf import drawing_to_dxf, inspect_dxf
from .generators import floor_plan, plot_layout, drawing_to_svg, autolisp_script
from .geometry import polygon_area, polygon_perimeter, convert_unit, staircase
from . import advanced as adv

class Session:
    def __init__(self):
        self.drawing = Drawing()
        self.history: list[list] = []
    def snapshot(self):
        self.history.append(copy.deepcopy(self.drawing.entities))
        return {"version": len(self.history), "entity_count": len(self.drawing.entities)}

SESSION = Session()

def _schema(props, required=()):
    return {"type": "object", "properties": props, "required": list(required)}

N = {"type": "number"}; S = {"type": "string"}; A = {"type": "array"}; O = {"type": "object"}; B = {"type": "boolean"}

TOOLS = [
 ("create_drawing", "Start a new drawing session", _schema({"name": S, "units": S})),
 ("add_layer", "Add/set a layer with ACI color", _schema({"name": S, "color": N}, ["name"])),
 ("add_line", "Add LINE entity", _schema({"x1": N, "y1": N, "x2": N, "y2": N, "layer": S}, ["x1", "y1", "x2", "y2"])),
 ("add_circle", "Add CIRCLE entity", _schema({"cx": N, "cy": N, "radius": N, "layer": S}, ["cx", "cy", "radius"])),
 ("add_arc", "Add ARC entity (degrees)", _schema({"cx": N, "cy": N, "radius": N, "start_deg": N, "end_deg": N, "layer": S}, ["cx", "cy", "radius", "start_deg", "end_deg"])),
 ("add_rectangle", "Add closed rectangle polyline", _schema({"x": N, "y": N, "width": N, "height": N, "layer": S}, ["x", "y", "width", "height"])),
 ("add_polyline", "Add polyline from points [[x,y],...]", _schema({"points": A, "closed": B, "layer": S}, ["points"])),
 ("add_text", "Add TEXT label", _schema({"x": N, "y": N, "text": S, "height": N, "layer": S}, ["x", "y", "text"])),
 ("add_dimension", "Add dimension line + label", _schema({"x1": N, "y1": N, "x2": N, "y2": N, "offset": N}, ["x1", "y1", "x2", "y2"])),
 ("hatch_boundary", "Hatch a boundary polygon (pattern lines)", _schema({"points": A, "spacing": N}, ["points"])),
 ("add_block", "Define a block from entity dicts", _schema({"name": S, "entities": A}, ["name", "entities"])),
 ("insert_block", "Insert a defined block", _schema({"name": S, "x": N, "y": N, "scale": N, "rotation_deg": N}, ["name", "x", "y"])),
 ("floor_plan", "Generate floor plan from rooms/doors/windows JSON", _schema({"rooms": A, "doors": A, "windows": A, "title": S}, ["rooms"])),
 ("plot_layout", "Katha plot boundary, setbacks, road, coverage", _schema({"width_ft": N, "depth_ft": N, "setback_ft": N, "road_side": S, "label": S}, ["width_ft", "depth_ft"])),
 ("staircase_calc", "Stair riser/tread/run/angle calculator", _schema({"floor_height_ft": N, "riser_in": N, "tread_in": N}, ["floor_height_ft"])),
 ("area_calc", "Polygon area + perimeter (sqft/katha/decimal)", _schema({"points": A}, ["points"])),
 ("unit_convert", "Convert ft/inch/m and sqft/katha/decimal/acre", _schema({"value": N, "from_unit": S, "to_unit": S}, ["value", "from_unit", "to_unit"])),
 ("export_dxf", "Export session drawing as DXF R12/R2000 text", _schema({"version": S})),
 ("dxf_inspect", "Inspect DXF text: version/sections/entities/layers", _schema({"dxf_text": S}, ["dxf_text"])),
 ("autolisp_script", "Generate AutoLISP TN-DRAW script for AutoCAD", _schema({})),
 ("drawing_to_svg", "SVG preview of session drawing", _schema({"width": N, "height": N})),
 ("validate_drawing", "Validate entities/layers/blocks", _schema({})),
 ("export_bom", "Bill of materials: entity counts + lengths", _schema({})),
 ("parametric_room", "Grid-snapped room with wall-thickness auto-offset", _schema({"x": N, "y": N, "width": N, "height": N, "wall_thickness": N, "grid": N}, ["x", "y", "width", "height"])),
 ("check_constraints", "Room area/width/overlap constraints", _schema({"rooms": A}, ["rooms"])),
 ("layout_score", "Generative layout adjacency scoring", _schema({"rooms": A, "wishes": A}, ["rooms"])),
 ("orientation_hints", "Optional orientation/vastu-ish hints", _schema({"rooms": A, "facing": S}, ["rooms"])),
 ("structural_grid", "Column/beam concept grid from span rules", _schema({"width_ft": N, "depth_ft": N, "max_span_ft": N}, ["width_ft", "depth_ft"])),
 ("quantity_takeoff", "Brick/cement/sand/rod rough estimate", _schema({"wall_length_ft": N, "wall_height_ft": N, "floor_area_sqft": N, "rates": O}, ["wall_length_ft"])),
 ("boq_export", "BOQ CSV from takeoff + unit prices", _schema({"wall_length_ft": N, "floor_area_sqft": N, "unit_prices": O}, ["wall_length_ft"])),
 ("window_hints", "Sunlight/ventilation window sizing hints", _schema({"rooms": A, "facing": S}, ["rooms"])),
 ("isometric_preview", "3D extrusion isometric SVG from rooms", _schema({"rooms": A, "wall_height_ft": N}, ["rooms"])),
 ("aia_layer", "Map name to AIA CAD layer standard", _schema({"name": S}, ["name"])),
 ("audit_repair", "Audit drawing and remove degenerate entities", _schema({})),
 ("parse_command", "Parse Bangla/English command to design spec", _schema({"text": S}, ["text"])),
 ("rajuk_check", "General Dhaka FAR/coverage/setback guidance (verify officially)", _schema({"plot_katha": N, "road_width_ft": N, "floors": N, "ground_coverage_pct": N, "far": N}, ["plot_katha", "road_width_ft", "floors"])),
 ("snapshot_history", "Snapshot drawing version for diff", _schema({})),
 ("history_diff", "Diff last snapshot vs current drawing", _schema({})),
]

def call_tool(name: str, args: dict):
    d = SESSION.drawing
    a = args or {}
    if name == "create_drawing":
        SESSION.drawing = Drawing(name=a.get("name", "Untitled"), units=a.get("units", "ft"))
        SESSION.history = []
        return {"created": SESSION.drawing.name, "units": SESSION.drawing.units,
                "layers": sorted(SESSION.drawing.layers)}
    if name == "add_layer": return d.add_layer(a["name"], a.get("color", 7))
    if name == "add_line": return d.add_line(a["x1"], a["y1"], a["x2"], a["y2"], a.get("layer", "0"))
    if name == "add_circle": return d.add_circle(a["cx"], a["cy"], a["radius"], a.get("layer", "0"))
    if name == "add_arc": return d.add_arc(a["cx"], a["cy"], a["radius"], a["start_deg"], a["end_deg"], a.get("layer", "DOOR"))
    if name == "add_rectangle": return d.add_rectangle(a["x"], a["y"], a["width"], a["height"], a.get("layer", "WALL"))
    if name == "add_polyline": return d.add_polyline(a["points"], a.get("closed", False), a.get("layer", "0"))
    if name == "add_text": return d.add_text(a["x"], a["y"], a["text"], a.get("height", 1.0), a.get("layer", "TEXT"))
    if name == "add_dimension": return d.add_dimension(a["x1"], a["y1"], a["x2"], a["y2"], a.get("offset", 2.0))
    if name == "hatch_boundary": return d.hatch_boundary(a["points"], a.get("spacing", 1.0))
    if name == "add_block": return d.add_block(a["name"], a["entities"])
    if name == "insert_block": return d.insert_block(a["name"], a["x"], a["y"], a.get("scale", 1.0), a.get("rotation_deg", 0.0))
    if name == "floor_plan": return floor_plan(d, a["rooms"], a.get("doors"), a.get("windows"), a.get("title", "Floor Plan"))
    if name == "plot_layout": return plot_layout(d, a["width_ft"], a["depth_ft"], a.get("setback_ft", 3.0), a.get("road_side", "south"), a.get("label", "Plot"))
    if name == "staircase_calc": return staircase(a["floor_height_ft"], a.get("riser_in", 7.0), a.get("tread_in", 10.0))
    if name == "area_calc":
        pts = [tuple(p) for p in a["points"]]; area = polygon_area(pts)
        return {"area_sqft": round(area, 3), "area_katha": round(area/720, 4),
                "area_decimal": round(area/435.6, 4), "perimeter_ft": round(polygon_perimeter(pts), 3)}
    if name == "unit_convert": return convert_unit(a["value"], a["from_unit"], a["to_unit"])
    if name == "export_dxf":
        dxf = drawing_to_dxf(d, a.get("version", "R12"))
        return {"version": a.get("version", "R12"), "bytes": len(dxf.encode()), "dxf": dxf}
    if name == "dxf_inspect": return inspect_dxf(a["dxf_text"])
    if name == "autolisp_script": return {"script": autolisp_script(d)}
    if name == "drawing_to_svg": return {"svg": drawing_to_svg(d, int(a.get("width", 1000)), int(a.get("height", 700)))}
    if name == "validate_drawing": return d.validate()
    if name == "export_bom": return d.bom()
    if name == "parametric_room": return adv.parametric_rectangle(d, a["x"], a["y"], a["width"], a["height"], a.get("wall_thickness", 0.42), a.get("grid", 0.5))
    if name == "check_constraints": return adv.check_constraints(a["rooms"])
    if name == "layout_score": return adv.layout_score(a["rooms"], a.get("wishes"))
    if name == "orientation_hints": return adv.orientation_hints(a["rooms"], a.get("facing", "south"))
    if name == "structural_grid": return adv.structural_grid(d, a["width_ft"], a["depth_ft"], a.get("max_span_ft", 15.0))
    if name == "quantity_takeoff": return adv.quantity_takeoff(a["wall_length_ft"], a.get("wall_height_ft", 10), a.get("floor_area_sqft", 0), a.get("rates"))
    if name == "boq_export":
        return adv.boq_csv(adv.quantity_takeoff(a["wall_length_ft"], 10, a.get("floor_area_sqft", 0)), a.get("unit_prices"))
    if name == "window_hints": return adv.window_hints(a["rooms"], a.get("facing", "south"))
    if name == "isometric_preview": return {"svg": adv.isometric_svg(a["rooms"], a.get("wall_height_ft", 10))}
    if name == "aia_layer": return {"input": a["name"], "aia_layer": adv.aia_layer(a["name"])}
    if name == "audit_repair": return adv.audit_repair(d)
    if name == "parse_command": return adv.parse_command(a["text"])
    if name == "rajuk_check": return adv.rajuk_check(a["plot_katha"], a["road_width_ft"], a["floors"], a.get("ground_coverage_pct"), a.get("far"))
    if name == "snapshot_history": return SESSION.snapshot()
    if name == "history_diff":
        old = SESSION.history[-1] if SESSION.history else []
        return adv.history_diff(old, d.entities)
    raise ValueError(f"unknown tool {name}")
