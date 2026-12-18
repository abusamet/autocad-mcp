# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""Generators: floor plan, plot layout, SVG preview, AutoLISP script."""
from __future__ import annotations
import html, math
from .drawing import Drawing
from .geometry import polygon_area, bounds, AREA_SQFT

def floor_plan(d: Drawing, rooms, doors=None, windows=None, title="Floor Plan"):
    """rooms: [{name,x,y,width,height}]; doors/windows: [{x,y,width,angle_deg}]."""
    if not rooms:
        raise ValueError("at least one room required")
    total_area = 0.0
    for r in rooms:
        x, y, w, h = float(r["x"]), float(r["y"]), float(r["width"]), float(r["height"])
        d.add_rectangle(x, y, w, h, layer="WALL")
        d.add_text(x + w/2 - len(r["name"])*0.35, y + h/2, r["name"], height=1.0)
        d.add_text(x + w/2 - 2, y + h/2 - 1.6, f"{w:g} x {h:g} ft", height=0.7)
        total_area += w * h
    for door in doors or []:
        x, y, w = float(door["x"]), float(door["y"]), float(door.get("width", 3))
        a = float(door.get("angle_deg", 0))
        d.add_line(x, y, x + w*math.cos(math.radians(a)), y + w*math.sin(math.radians(a)), layer="DOOR")
        d.add_arc(x, y, w, a, a + 90, layer="DOOR")
    for win in windows or []:
        x, y, w = float(win["x"]), float(win["y"]), float(win.get("width", 4))
        d.add_line(x, y, x + w, y, layer="WINDOW")
        d.add_line(x, y + 0.4, x + w, y + 0.4, layer="WINDOW")
    b = bounds(d.all_points())
    d.add_text(b["min_x"], b["max_y"] + 3, title, height=1.6)
    d.add_dimension(b["min_x"], b["min_y"], b["max_x"], b["min_y"], offset=-3)
    return {"rooms": len(rooms), "doors": len(doors or []), "windows": len(windows or []),
            "total_room_area_sqft": round(total_area, 2),
            "total_room_area_katha": round(total_area / AREA_SQFT["katha"], 3),
            "entity_count": len(d.entities)}

def plot_layout(d: Drawing, width_ft, depth_ft, setback_ft=3.0, road_side="south", label="Plot"):
    if width_ft <= 0 or depth_ft <= 0:
        raise ValueError("plot width/depth must be positive")
    if setback_ft * 2 >= min(width_ft, depth_ft):
        raise ValueError("setback too large for plot")
    d.add_rectangle(0, 0, width_ft, depth_ft, layer="PLOT")
    d.add_rectangle(setback_ft, setback_ft, width_ft-2*setback_ft, depth_ft-2*setback_ft, layer="WALL")
    d.add_text(width_ft/2 - 3, depth_ft/2, label, height=1.4)
    d.add_text(width_ft/2 - 4, depth_ft/2 - 2.2, f"{width_ft:g} x {depth_ft:g} ft", height=0.9)
    road_y = -6 if road_side.lower() == "south" else depth_ft + 2
    d.add_rectangle(0, road_y, width_ft, 4, layer="HATCH")
    d.add_text(width_ft/2 - 2, road_y + 1.4, "ROAD", height=1.0)
    d.add_dimension(0, 0, width_ft, 0, offset=-2)
    d.add_dimension(0, 0, 0, depth_ft, offset=-2)
    area = width_ft * depth_ft
    buildable = (width_ft-2*setback_ft) * (depth_ft-2*setback_ft)
    return {"plot_area_sqft": area, "plot_area_katha": round(area/AREA_SQFT["katha"], 3),
            "plot_area_decimal": round(area/AREA_SQFT["decimal"], 3),
            "buildable_sqft": buildable, "coverage_pct": round(buildable/area*100, 2),
            "setback_ft": setback_ft, "entity_count": len(d.entities)}

def drawing_to_svg(d: Drawing, width=1000, height=700) -> str:
    b = bounds(d.all_points())
    pad = 40
    sx = (width-2*pad) / max(b["width"], 1)
    sy = (height-2*pad) / max(b["height"], 1)
    s = min(sx, sy)
    def X(x): return pad + (x-b["min_x"])*s
    def Y(y): return height - pad - (y-b["min_y"])*s
    colors = {"WALL": "#0A1F44", "DOOR": "#1a9850", "WINDOW": "#2471a3", "TEXT": "#7d6608",
              "DIM": "#c0392b", "PLOT": "#6c3483", "HATCH": "#95a5a6", "0": "#222"}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="#ffffff"/>']
    for e in d.entities:
        c = colors.get(e["layer"], "#222")
        t = e["type"]
        if t in ("LINE", "DIMENSION"):
            yoff = e.get("offset", 0) if t == "DIMENSION" else 0
            parts.append(f'<line x1="{X(e["x1"]):.1f}" y1="{Y(e["y1"]+yoff):.1f}" x2="{X(e["x2"]):.1f}" '
                         f'y2="{Y(e["y2"]+yoff):.1f}" stroke="{c}" stroke-width="2"/>')
            if t == "DIMENSION":
                parts.append(f'<text x="{X((e["x1"]+e["x2"])/2):.1f}" y="{Y((e["y1"]+e["y2"])/2+yoff)-4:.1f}" '
                             f'font-size="13" fill="{c}" text-anchor="middle">{html.escape(e["label"])}</text>')
        elif t == "CIRCLE":
            parts.append(f'<circle cx="{X(e["cx"]):.1f}" cy="{Y(e["cy"]):.1f}" r="{e["radius"]*s:.1f}" '
                         f'fill="none" stroke="{c}" stroke-width="2"/>')
        elif t == "ARC":
            x1 = e["cx"]+e["radius"]*math.cos(math.radians(e["start_deg"]))
            y1 = e["cy"]+e["radius"]*math.sin(math.radians(e["start_deg"]))
            x2 = e["cx"]+e["radius"]*math.cos(math.radians(e["end_deg"]))
            y2 = e["cy"]+e["radius"]*math.sin(math.radians(e["end_deg"]))
            parts.append(f'<path d="M {X(x1):.1f} {Y(y1):.1f} A {e["radius"]*s:.1f} {e["radius"]*s:.1f} 0 0 0 '
                         f'{X(x2):.1f} {Y(y2):.1f}" fill="none" stroke="{c}" stroke-width="2"/>')
        elif t == "POLYLINE":
            pts = " ".join(f'{X(x):.1f},{Y(y):.1f}' for x, y in e["points"])
            tag = "polygon" if e["closed"] else "polyline"
            parts.append(f'<{tag} points="{pts}" fill="none" stroke="{c}" stroke-width="2.5"/>')
        elif t == "TEXT":
            parts.append(f'<text x="{X(e["x"]):.1f}" y="{Y(e["y"]):.1f}" font-size="{max(11, e["height"]*s):.0f}" '
                         f'fill="{c}">{html.escape(e["text"])}</text>')
        elif t == "INSERT":
            parts.append(f'<text x="{X(e["x"]):.1f}" y="{Y(e["y"]):.1f}" font-size="13" fill="{c}">'
                         f'[{html.escape(e["block"])}]</text>')
    parts.append("</svg>")
    return "\n".join(parts)

def autolisp_script(d: Drawing) -> str:
    lines = [";; Generated by autocad-mcp (Abu Samet Ibna Haque) - run with APPLOAD in AutoCAD",
             "(defun c:TN-DRAW ()"]
    for name, color in sorted(d.layers.items()):
        lines.append(f'  (command "._LAYER" "_M" "{name}" "_C" "{color}" "" "")')
    for e in d.entities:
        t = e["type"]
        if t == "LINE":
            lines.append(f'  (command "._LINE" "{e["x1"]},{e["y1"]}" "{e["x2"]},{e["y2"]}" "")')
        elif t == "CIRCLE":
            lines.append(f'  (command "._CIRCLE" "{e["cx"]},{e["cy"]}" "{e["radius"]}")')
        elif t == "TEXT":
            safe = e["text"].replace('"', "'")
            lines.append(f'  (command "._TEXT" "{e["x"]},{e["y"]}" "{e["height"]}" "0" "{safe}")')
        elif t == "POLYLINE":
            pts = " ".join(f'"{x},{y}"' for x, y in e["points"])
            close = ' "_C"' if e["closed"] else ' ""'
            lines.append(f'  (command "._PLINE" {pts}{close})')
        elif t == "INSERT":
            lines.append(f'  (command "._INSERT" "{e["block"]}" "{e["x"]},{e["y"]}" '
                         f'"{e["scale"]}" "{e["scale"]}" "{e["rotation_deg"]}")')
    lines += ['  (command "._ZOOM" "_E")', '  (princ "\\nTN-DRAW complete.")', "  (princ))"]
    return "\n".join(lines) + "\n"
