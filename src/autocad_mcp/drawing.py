# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""In-memory drawing model: layers, entities, blocks."""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Any

DEFAULT_LAYERS = {"0": 7, "WALL": 7, "DOOR": 3, "WINDOW": 5, "TEXT": 2,
                  "DIM": 1, "PLOT": 6, "HATCH": 8, "FURNITURE": 4}

@dataclass
class Drawing:
    name: str = "Untitled"
    units: str = "ft"
    layers: dict[str, int] = field(default_factory=lambda: dict(DEFAULT_LAYERS))
    entities: list[dict[str, Any]] = field(default_factory=list)
    blocks: dict[str, list[dict[str, Any]]] = field(default_factory=dict)

    def add_layer(self, name: str, color: int = 7) -> dict:
        name = name.strip().upper()
        if not name:
            raise ValueError("layer name required")
        self.layers[name] = int(color)
        return {"layer": name, "color": int(color), "layers": sorted(self.layers)}

    def _add(self, entity: dict) -> dict:
        entity.setdefault("layer", "0")
        entity["layer"] = str(entity["layer"]).upper()
        if entity["layer"] not in self.layers:
            self.layers[entity["layer"]] = 7
        entity["id"] = len(self.entities) + 1
        self.entities.append(entity)
        return {"added": entity["type"], "id": entity["id"], "layer": entity["layer"],
                "entity_count": len(self.entities)}

    def add_line(self, x1, y1, x2, y2, layer="0"):
        return self._add({"type": "LINE", "layer": layer, "x1": float(x1), "y1": float(y1),
                          "x2": float(x2), "y2": float(y2)})

    def add_circle(self, cx, cy, radius, layer="0"):
        if radius <= 0: raise ValueError("radius must be positive")
        return self._add({"type": "CIRCLE", "layer": layer, "cx": float(cx), "cy": float(cy),
                          "radius": float(radius)})

    def add_arc(self, cx, cy, radius, start_deg, end_deg, layer="DOOR"):
        if radius <= 0: raise ValueError("radius must be positive")
        return self._add({"type": "ARC", "layer": layer, "cx": float(cx), "cy": float(cy),
                          "radius": float(radius), "start_deg": float(start_deg),
                          "end_deg": float(end_deg)})

    def add_polyline(self, points, closed=False, layer="0"):
        pts = [[float(x), float(y)] for x, y in points]
        if len(pts) < 2: raise ValueError("polyline needs at least 2 points")
        return self._add({"type": "POLYLINE", "layer": layer, "points": pts, "closed": bool(closed)})

    def add_rectangle(self, x, y, width, height, layer="WALL"):
        if width <= 0 or height <= 0: raise ValueError("width/height must be positive")
        return self.add_polyline([(x, y), (x+width, y), (x+width, y+height), (x, y+height)],
                                 closed=True, layer=layer)

    def add_text(self, x, y, text, height=1.0, layer="TEXT"):
        if not str(text).strip(): raise ValueError("text required")
        return self._add({"type": "TEXT", "layer": layer, "x": float(x), "y": float(y),
                          "text": str(text), "height": float(height)})

    def add_dimension(self, x1, y1, x2, y2, offset=2.0, layer="DIM"):
        length = math.dist((x1, y1), (x2, y2))
        return self._add({"type": "DIMENSION", "layer": layer, "x1": float(x1), "y1": float(y1),
                          "x2": float(x2), "y2": float(y2), "offset": float(offset),
                          "length": round(length, 4), "label": f"{length:.2f} {self.units}"})

    def hatch_boundary(self, points, spacing=1.0, layer="HATCH"):
        pts = [[float(x), float(y)] for x, y in points]
        if len(pts) < 3: raise ValueError("hatch boundary needs at least 3 points")
        self.add_polyline(pts, closed=True, layer=layer)
        min_x, max_x = min(p[0] for p in pts), max(p[0] for p in pts)
        min_y, max_y = min(p[1] for p in pts), max(p[1] for p in pts)
        # Diagonal pattern clipped to bounding box (documented approximation).
        lines, x = 0, min_x - (max_y - min_y)
        while x < max_x:
            self.add_line(max(x, min_x), min_y, min(x + (max_y-min_y), max_x), max_y, layer=layer)
            lines += 1; x += max(spacing, 0.1)
        return {"hatched": True, "pattern_lines": lines, "entity_count": len(self.entities)}

    def add_block(self, name, entities):
        name = name.strip().upper()
        if not name or not entities: raise ValueError("block name and entities required")
        self.blocks[name] = entities
        return {"block": name, "entity_count": len(entities), "blocks": sorted(self.blocks)}

    def insert_block(self, name, x, y, scale=1.0, rotation_deg=0.0, layer="0"):
        name = name.strip().upper()
        if name not in self.blocks: raise ValueError(f"unknown block {name}")
        return self._add({"type": "INSERT", "layer": layer, "block": name, "x": float(x),
                          "y": float(y), "scale": float(scale), "rotation_deg": float(rotation_deg)})

    def all_points(self):
        pts = []
        for e in self.entities:
            t = e["type"]
            if t in ("LINE", "DIMENSION"): pts += [(e["x1"], e["y1"]), (e["x2"], e["y2"])]
            elif t in ("CIRCLE", "ARC"): pts += [(e["cx"]-e["radius"], e["cy"]-e["radius"]),
                                                 (e["cx"]+e["radius"], e["cy"]+e["radius"])]
            elif t == "POLYLINE": pts += [tuple(p) for p in e["points"]]
            elif t in ("TEXT", "INSERT"): pts.append((e["x"], e["y"]))
        return pts

    def validate(self):
        issues = []
        if not self.entities: issues.append("drawing has no entities")
        for e in self.entities:
            if e["layer"] not in self.layers: issues.append(f"entity {e['id']} on missing layer")
            if e["type"] == "LINE" and math.dist((e["x1"], e["y1"]), (e["x2"], e["y2"])) == 0:
                issues.append(f"entity {e['id']} zero-length line")
            if e["type"] == "TEXT" and not e["text"].strip():
                issues.append(f"entity {e['id']} empty text")
            if e["type"] == "INSERT" and e["block"] not in self.blocks:
                issues.append(f"entity {e['id']} inserts missing block {e['block']}")
        return {"valid": not issues, "issues": issues, "entity_count": len(self.entities),
                "layers": sorted(self.layers), "blocks": sorted(self.blocks)}

    def bom(self):
        from collections import Counter
        counts = Counter(e["type"] for e in self.entities)
        by_layer = Counter(e["layer"] for e in self.entities)
        line_length = sum(math.dist((e["x1"], e["y1"]), (e["x2"], e["y2"]))
                          for e in self.entities if e["type"] == "LINE")
        wall_length = 0.0
        for e in self.entities:
            if e["type"] == "POLYLINE":
                pts = e["points"] + ([e["points"][0]] if e["closed"] else [])
                wall_length += sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        return {"entity_counts": dict(counts), "by_layer": dict(by_layer),
                "total_entities": len(self.entities), "line_length": round(line_length, 3),
                "polyline_length": round(wall_length, 3), "units": self.units}
