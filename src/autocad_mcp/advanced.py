# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""Advanced: parametric, generative layout, structural grid, takeoff/BOQ,
sunlight hints, isometric 3D preview, audit/repair, NL parser, history diff."""
from __future__ import annotations
import csv, io, math, re
from .drawing import Drawing
from .geometry import polygon_area, AREA_SQFT

AIA_LAYERS = {"wall": "A-WALL", "door": "A-DOOR", "window": "A-GLAZ", "text": "A-ANNO-TEXT",
              "dim": "A-ANNO-DIMS", "plot": "C-PROP-LINE", "hatch": "A-FLOR-PATT",
              "column": "S-COLS", "beam": "S-BEAM", "grid": "S-GRID", "furniture": "A-FURN"}

def aia_layer(name: str) -> str:
    return AIA_LAYERS.get(name.strip().lower(), "A-" + re.sub(r"[^A-Z0-9]+", "-", name.upper()).strip("-"))

def grid_snap(value: float, grid: float = 0.5) -> float:
    if grid <= 0: raise ValueError("grid must be positive")
    return round(round(value / grid) * grid, 6)

def parametric_rectangle(d: Drawing, x, y, width, height, wall_thickness=0.42, grid=0.5, layer="WALL"):
    """Snap to grid, draw outer+inner wall faces (auto-offset by thickness)."""
    x, y = grid_snap(x, grid), grid_snap(y, grid)
    width, height = grid_snap(width, grid), grid_snap(height, grid)
    if width <= 2*wall_thickness or height <= 2*wall_thickness:
        raise ValueError("room smaller than wall thickness")
    d.add_rectangle(x, y, width, height, layer=layer)
    t = wall_thickness
    d.add_rectangle(x+t, y+t, width-2*t, height-2*t, layer=layer)
    return {"x": x, "y": y, "width": width, "height": height, "wall_thickness_ft": t,
            "carpet_area_sqft": round((width-2*t)*(height-2*t), 2),
            "gross_area_sqft": round(width*height, 2), "entity_count": len(d.entities)}

def check_constraints(rooms, min_room_area=70, min_width=7):
    issues = []
    for r in rooms:
        if r["width"]*r["height"] < min_room_area:
            issues.append(f"{r['name']} area below {min_room_area} sqft")
        if min(r["width"], r["height"]) < min_width:
            issues.append(f"{r['name']} narrow side below {min_width} ft")
    for i, a in enumerate(rooms):
        for b in rooms[i+1:]:
            overlap = not (a["x"]+a["width"] <= b["x"] or b["x"]+b["width"] <= a["x"] or
                           a["y"]+a["height"] <= b["y"] or b["y"]+b["height"] <= a["y"])
            if overlap:
                issues.append(f"{a['name']} overlaps {b['name']}")
    return {"ok": not issues, "issues": issues}

def _adjacent(a, b):
    return (abs(a["x"]+a["width"]-b["x"]) < 0.01 or abs(b["x"]+b["width"]-a["x"]) < 0.01 or
            abs(a["y"]+a["height"]-b["y"]) < 0.01 or abs(b["y"]+b["height"]-a["y"]) < 0.01)

def layout_score(rooms, wishes=None):
    """Score adjacency wishes: [{a,b,weight}] positive want together, negative apart."""
    by = {r["name"].lower(): r for r in rooms}
    score, detail = 0.0, []
    for w in wishes or []:
        a, b = by.get(w["a"].lower()), by.get(w["b"].lower())
        if not a or not b:
            detail.append(f"{w['a']}-{w['b']}: room missing"); continue
        adj = _adjacent(a, b)
        gained = w.get("weight", 1) if adj else 0
        score += gained
        detail.append(f"{w['a']}-{w['b']}: {'adjacent' if adj else 'not adjacent'} (+{gained})")
    return {"score": score, "detail": detail}

def orientation_hints(rooms, facing="south"):
    hints = []
    for r in rooms:
        n = r["name"].lower()
        if "kitchen" in n:
            hints.append(f"{r['name']}: south-east preferred for morning light/ventilation (optional vastu-ish hint)")
        elif "bed" in n:
            hints.append(f"{r['name']}: south-west quieter/cooler evening side preferred (optional hint)")
        elif "living" in n or "drawing" in n:
            hints.append(f"{r['name']}: near entrance, {facing}-facing windows for daylight")
        elif "bath" in n or "toilet" in n:
            hints.append(f"{r['name']}: ventilator on external wall, avoid above kitchen if multi-storey")
    return {"facing": facing, "hints": hints, "note": "orientation hints are optional guidance, not code compliance"}

def structural_grid(d: Drawing, width_ft, depth_ft, max_span_ft=15.0, column_size_ft=1.0):
    if width_ft <= 0 or depth_ft <= 0 or max_span_ft <= 0:
        raise ValueError("positive dimensions required")
    nx = max(1, math.ceil(width_ft / max_span_ft))
    ny = max(1, math.ceil(depth_ft / max_span_ft))
    xs = [round(i*width_ft/nx, 3) for i in range(nx+1)]
    ys = [round(j*depth_ft/ny, 3) for j in range(ny+1)]
    cols = 0
    for x in xs:
        for y in ys:
            d.add_rectangle(x-column_size_ft/2, y-column_size_ft/2, column_size_ft, column_size_ft, layer="S-COLS")
            cols += 1
    beams = 0
    for y in ys:
        d.add_line(0, y, width_ft, y, layer="S-BEAM"); beams += 1
    for x in xs:
        d.add_line(x, 0, x, depth_ft, layer="S-BEAM"); beams += 1
    return {"bays_x": nx, "bays_y": ny, "span_x_ft": round(width_ft/nx, 2),
            "span_y_ft": round(depth_ft/ny, 2), "columns": cols, "beam_lines": beams,
            "note": "concept grid only; structural design must be checked by a licensed engineer"}

def quantity_takeoff(wall_length_ft, wall_height_ft=10, floor_area_sqft=0, rates=None):
    """Rough estimate only. Default rates are configurable placeholders, not market prices."""
    r = {"brick_per_sqft_wall": 5.5, "cement_bag_per_100sqft_wall": 1.2,
         "rod_kg_per_sqft_floor": 3.5, "sand_cft_per_100sqft_wall": 18}
    if rates: r.update(rates)
    wall_area = wall_length_ft * wall_height_ft
    items = [
        {"item": "Brick (5 inch wall, approx)", "qty": round(wall_area*r["brick_per_sqft_wall"]), "unit": "pcs"},
        {"item": "Cement (wall plaster/masonry approx)", "qty": round(wall_area/100*r["cement_bag_per_100sqft_wall"], 1), "unit": "bag"},
        {"item": "Sand (approx)", "qty": round(wall_area/100*r["sand_cft_per_100sqft_wall"], 1), "unit": "cft"},
        {"item": "Rod/rebar (floor slab approx)", "qty": round(floor_area_sqft*r["rod_kg_per_sqft_floor"], 1), "unit": "kg"},
    ]
    return {"wall_area_sqft": wall_area, "floor_area_sqft": floor_area_sqft, "items": items,
            "rates_used": r, "disclaimer": "Rough estimate only - verify with engineer/contractor and current market rates"}

def boq_csv(takeoff, unit_prices=None):
    prices = unit_prices or {}
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["Item", "Quantity", "Unit", "Unit Price (BDT)", "Amount (BDT)"])
    total = 0.0
    for it in takeoff["items"]:
        price = float(prices.get(it["item"], 0))
        amount = round(it["qty"]*price, 2); total += amount
        w.writerow([it["item"], it["qty"], it["unit"], price, amount])
    w.writerow(["TOTAL (priced items only)", "", "", "", round(total, 2)])
    return {"csv": buf.getvalue(), "total_bdt": round(total, 2),
            "note": "unit prices default 0 - supply current market rates"}

def window_hints(rooms, facing="south"):
    hints = []
    for r in rooms:
        area = r["width"]*r["height"]
        needed = round(area*0.10, 1)  # common 10% glazing rule of thumb
        hints.append({"room": r["name"], "floor_area_sqft": area,
                      "suggested_window_area_sqft": needed,
                      "hint": f"place window on {facing}/external wall; cross-ventilation if opposite opening possible"})
    return {"facing": facing, "rooms": hints, "note": "10% glazing rule of thumb, verify local code"}

def isometric_svg(rooms, wall_height_ft=10, width=1000, height=700):
    if not rooms: raise ValueError("rooms required")
    max_x = max(r["x"]+r["width"] for r in rooms); max_y = max(r["y"]+r["height"] for r in rooms)
    scale = min((width-160)/max(max_x+max_y*0.5, 1), (height-220)/max(max_y*0.5+wall_height_ft, 1))
    def P(x, y, z=0):
        return (80+(x+y*0.5)*scale, height-100-(y*0.5+z)*scale)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
             '<rect width="100%" height="100%" fill="#f7f9fc"/>']
    for r in sorted(rooms, key=lambda r: -(r["x"]+r["y"])):
        x, y, w, h = r["x"], r["y"], r["width"], r["height"]; z = wall_height_ft
        floor = [P(x, y), P(x+w, y), P(x+w, y+h), P(x, y+h)]
        top = [P(x, y, z), P(x+w, y, z), P(x+w, y+h, z), P(x, y+h, z)]
        def poly(pts, fill, op=0.9):
            return '<polygon points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts) + \
                   f'" fill="{fill}" fill-opacity="{op}" stroke="#0A1F44" stroke-width="1.5"/>'
        parts.append(poly([floor[0], floor[1], top[1], top[0]], "#d6e4f0"))
        parts.append(poly([floor[1], floor[2], top[2], top[1]], "#b9cfe6"))
        parts.append(poly(top, "#0A1F44", 0.15))
        cx, cy = P(x+w/2, y+h/2, z)
        parts.append(f'<text x="{cx:.1f}" y="{cy:.1f}" font-size="14" fill="#0A1F44" text-anchor="middle">{r["name"]}</text>')
    parts.append(f'<text x="80" y="50" font-size="20" fill="#0A1F44">3D Extrusion Preview (isometric, {wall_height_ft:g} ft walls)</text></svg>')
    return "\n".join(parts)

def audit_repair(d: Drawing):
    before = d.validate(); removed = []
    kept = []
    for e in d.entities:
        if e["type"] == "LINE" and (e["x1"], e["y1"]) == (e["x2"], e["y2"]):
            removed.append(e["id"]); continue
        if e["type"] == "TEXT" and not e["text"].strip():
            removed.append(e["id"]); continue
        if e["layer"] not in d.layers:
            d.layers[e["layer"]] = 7
        kept.append(e)
    d.entities = kept
    for i, e in enumerate(d.entities, 1): e["id"] = i
    return {"before": before, "removed_entity_ids": removed, "after": d.validate()}

_BN_NUM = {"ek": 1, "dui": 2, "tin": 3, "char": 4, "pach": 5, "এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5}
def parse_command(text: str):
    """Parse Bangla/Banglish/English: '3 katha plot e 2 bed room plan' -> spec."""
    t = text.lower()
    def num(patterns):
        for p in patterns:
            m = re.search(p, t)
            if m:
                v = m.group(1)
                return float(_BN_NUM.get(v, v)) if not v.replace(".", "").isdigit() else float(v)
        return None
    words = "|".join(_BN_NUM)
    katha = num([r"(\d+(?:\.\d+)?)\s*katha", rf"({words})\s*katha", r"(\d+(?:\.\d+)?)\s*কাঠা"])
    beds = num([r"(\d+)\s*(?:bed|bedroom)", rf"({words})\s*(?:bed|bedroom)", r"(\d+)\s*বেড"])
    baths = num([r"(\d+)\s*(?:bath|bathroom|toilet)", rf"({words})\s*(?:bath|bathroom)"])
    floors = num([r"(\d+)\s*(?:floor|stor(?:e)?y|tala)", rf"({words})\s*(?:tala|floor)"])
    spec = {"raw": text, "plot_katha": katha, "bedrooms": int(beds) if beds else None,
            "bathrooms": int(baths) if baths else None, "floors": int(floors) if floors else 1,
            "living": "living" in t or "drawing" in t, "kitchen": "kitchen" in t or "রান্না" in t,
            "facing": next((f for f in ("south", "north", "east", "west") if f in t), None)}
    if katha:
        spec["plot_sqft"] = katha * AREA_SQFT["katha"]
        side = math.sqrt(spec["plot_sqft"])
        spec["suggested_plot_ft"] = [round(side, 1), round(side, 1)]
    rooms = []
    for i in range(spec["bedrooms"] or 0): rooms.append(f"Bed {i+1}")
    if spec["living"]: rooms.append("Living")
    if spec["kitchen"]: rooms.append("Kitchen")
    for i in range(spec["bathrooms"] or 0): rooms.append(f"Bath {i+1}")
    spec["rooms"] = rooms
    return spec

def history_diff(old_entities, new_entities):
    def key(e): return (e["type"], e.get("layer"), str(sorted((k, str(v)) for k, v in e.items() if k != "id")))
    old = {key(e) for e in old_entities}; new = {key(e) for e in new_entities}
    return {"added": len(new-old), "removed": len(old-new), "unchanged": len(old & new),
            "old_count": len(old_entities), "new_count": len(new_entities)}

def rajuk_check(plot_katha, road_width_ft, floors, ground_coverage_pct=None, far=None):
    """General Dhaka guidance only (2025 rules summaries) - verify officially via RAJUK/ECPS."""
    if plot_katha <= 0 or road_width_ft <= 0 or floors <= 0:
        raise ValueError("positive plot/road/floors required")
    # Road FAR (own-house summaries): 20ft->2.5, 30->3.0, 40->3.5, 60->4.0 approx
    road_far = 2.5 if road_width_ft < 30 else 3.0 if road_width_ft < 40 else 3.5 if road_width_ft < 60 else 4.0
    coverage_cap = 70 if plot_katha <= 2 else 67.5 if plot_katha <= 3 else 65 if plot_katha <= 4 else 62.5 if plot_katha <= 6 else 60
    if floors <= 7:
        setbacks = {"front_m": 1.5, "side_m": 1.0, "rear_m": 1.25}
    elif floors <= 10:
        setbacks = {"front_m": 1.5, "side_m": 1.25, "rear_m": 2.0}
    else:
        setbacks = {"front_m": 1.5, "side_m": 3.0, "rear_m": 3.0}
    plot_sqft = plot_katha * AREA_SQFT["katha"]
    result = {"plot_katha": plot_katha, "plot_sqft": plot_sqft, "road_width_ft": road_width_ft,
              "road_far_general": road_far, "max_far_floor_area_sqft": round(plot_sqft*road_far),
              "ground_coverage_cap_pct_general": coverage_cap,
              "max_footprint_sqft": round(plot_sqft*coverage_cap/100),
              "setbacks_m_general": setbacks,
              "warnings": [], "disclaimer": "General guidance from public summaries of Dhaka Building Rules 2025; "
              "area/DAP FAR may be lower and governs. Verify officially with RAJUK/ECPS and a registered architect/engineer."}
    if ground_coverage_pct is not None and ground_coverage_pct > coverage_cap:
        result["warnings"].append(f"ground coverage {ground_coverage_pct}% exceeds general cap {coverage_cap}%")
    if far is not None and far > road_far:
        result["warnings"].append(f"FAR {far} exceeds general road FAR {road_far}")
    return result
