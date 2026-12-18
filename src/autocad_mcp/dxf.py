# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""DXF R12 (AC1009) ASCII writer and inspector, written from scratch."""
from __future__ import annotations
from collections import Counter
from .drawing import Drawing

def _pair(code, value):
    return f"{code:3d}\n{value}\n"

def _entity_dxf(e, version="R12"):
    t, layer = e["type"], e.get("layer", "0")
    out = ""
    if t == "LINE":
        out += _pair(0, "LINE") + _pair(8, layer) + _pair(10, e["x1"]) + _pair(20, e["y1"]) \
             + _pair(30, 0.0) + _pair(11, e["x2"]) + _pair(21, e["y2"]) + _pair(31, 0.0)
    elif t == "CIRCLE":
        out += _pair(0, "CIRCLE") + _pair(8, layer) + _pair(10, e["cx"]) + _pair(20, e["cy"]) \
             + _pair(30, 0.0) + _pair(40, e["radius"])
    elif t == "ARC":
        out += _pair(0, "ARC") + _pair(8, layer) + _pair(10, e["cx"]) + _pair(20, e["cy"]) \
             + _pair(30, 0.0) + _pair(40, e["radius"]) + _pair(50, e["start_deg"]) + _pair(51, e["end_deg"])
    elif t == "POLYLINE" and version == "R2000":
        out += _pair(0, "LWPOLYLINE") + _pair(8, layer) + _pair(90, len(e["points"])) + _pair(70, 1 if e["closed"] else 0)
        for x, y in e["points"]:
            out += _pair(10, x) + _pair(20, y)
    elif t == "POLYLINE":
        out += _pair(0, "POLYLINE") + _pair(8, layer) + _pair(66, 1) + _pair(70, 1 if e["closed"] else 0)
        for x, y in e["points"]:
            out += _pair(0, "VERTEX") + _pair(8, layer) + _pair(10, x) + _pair(20, y) + _pair(30, 0.0)
        out += _pair(0, "SEQEND") + _pair(8, layer)
    elif t == "TEXT":
        out += _pair(0, "TEXT") + _pair(8, layer) + _pair(10, e["x"]) + _pair(20, e["y"]) \
             + _pair(30, 0.0) + _pair(40, e["height"]) + _pair(1, e["text"])
    elif t == "DIMENSION":
        # R12-safe representation: dimension line + label text on DIM layer.
        out += _entity_dxf({"type": "LINE", "layer": layer, "x1": e["x1"], "y1": e["y1"]+e["offset"],
                            "x2": e["x2"], "y2": e["y2"]+e["offset"]})
        out += _entity_dxf({"type": "TEXT", "layer": layer, "x": (e["x1"]+e["x2"])/2,
                            "y": (e["y1"]+e["y2"])/2 + e["offset"] + 0.3,
                            "text": e["label"], "height": 0.8})
    elif t == "INSERT":
        out += _pair(0, "INSERT") + _pair(8, layer) + _pair(2, e["block"]) + _pair(10, e["x"]) \
             + _pair(20, e["y"]) + _pair(30, 0.0) + _pair(41, e["scale"]) + _pair(42, e["scale"]) \
             + _pair(50, e["rotation_deg"])
    return out

def drawing_to_dxf(d: Drawing, version: str = "R12") -> str:
    acadver = "AC1015" if version.upper() == "R2000" else "AC1009"
    out = _pair(0, "SECTION") + _pair(2, "HEADER") + _pair(9, "$ACADVER") + _pair(1, acadver) \
        + _pair(9, "$INSUNITS") + _pair(70, 2) + _pair(0, "ENDSEC")
    out += _pair(0, "SECTION") + _pair(2, "TABLES") + _pair(0, "TABLE") + _pair(2, "LAYER") \
        + _pair(70, len(d.layers))
    for name, color in sorted(d.layers.items()):
        out += _pair(0, "LAYER") + _pair(2, name) + _pair(70, 0) + _pair(62, color) + _pair(6, "CONTINUOUS")
    out += _pair(0, "ENDTAB") + _pair(0, "ENDSEC")
    out += _pair(0, "SECTION") + _pair(2, "BLOCKS")
    for name, entities in sorted(d.blocks.items()):
        out += _pair(0, "BLOCK") + _pair(8, "0") + _pair(2, name) + _pair(70, 0) \
             + _pair(10, 0.0) + _pair(20, 0.0) + _pair(30, 0.0)
        for e in entities:
            out += _entity_dxf(e, version)
        out += _pair(0, "ENDBLK") + _pair(8, "0")
    out += _pair(0, "ENDSEC")
    out += _pair(0, "SECTION") + _pair(2, "ENTITIES")
    for e in d.entities:
        out += _entity_dxf(e, version)
    out += _pair(0, "ENDSEC") + _pair(0, "EOF")
    return out

def inspect_dxf(text: str) -> dict:
    lines = [ln.strip() for ln in text.splitlines()]
    pairs = [(lines[i], lines[i+1]) for i in range(0, len(lines)-1, 2)]
    types, layers, sections = Counter(), set(), []
    version = None
    for i, (code, value) in enumerate(pairs):
        if code == "2" and i > 0 and pairs[i-1] == ("0", "SECTION"):
            sections.append(value)
        if code == "1" and i > 0 and pairs[i-1][1] == "$ACADVER":
            version = value
        if code == "0" and value not in ("SECTION", "ENDSEC", "EOF", "TABLE", "ENDTAB"):
            types[value] += 1
        if code == "8":
            layers.add(value)
    return {"version": version, "sections": sections, "entity_counts": dict(types),
            "layers": sorted(layers), "total_records": sum(types.values())}
