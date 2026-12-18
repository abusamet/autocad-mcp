# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""CLI: serve MCP, demo floor plan, inspect DXF, converters."""
from __future__ import annotations
import argparse, json, os, sys
from .drawing import Drawing
from .dxf import drawing_to_dxf, inspect_dxf
from .generators import floor_plan, plot_layout, drawing_to_svg, autolisp_script
from .geometry import convert_unit, staircase
from .advanced import parse_command, isometric_svg, rajuk_check
from .server import serve

DEMO_ROOMS = [
    {"name": "Living", "x": 0, "y": 0, "width": 16, "height": 12},
    {"name": "Bed 1", "x": 16, "y": 0, "width": 14, "height": 12},
    {"name": "Kitchen", "x": 0, "y": 12, "width": 10, "height": 9},
    {"name": "Bed 2", "x": 10, "y": 12, "width": 12, "height": 11},
    {"name": "Bath", "x": 22, "y": 12, "width": 8, "height": 7},
]

def demo(out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    d = Drawing(name="Demo Floor Plan")
    summary = floor_plan(d, DEMO_ROOMS,
                         doors=[{"x": 16, "y": 2, "width": 3, "angle_deg": 90},
                                {"x": 10, "y": 12, "width": 2.5, "angle_deg": 0}],
                         windows=[{"x": 4, "y": 0, "width": 5}, {"x": 19, "y": 0, "width": 5}],
                         title="Demo 2-Bed Floor Plan (fictional)")
    files = {}
    for name, content in [("floor_plan.dxf", drawing_to_dxf(d)),
                          ("floor_plan_r2000.dxf", drawing_to_dxf(d, "R2000")),
                          ("floor_plan.svg", drawing_to_svg(d)),
                          ("isometric.svg", isometric_svg(DEMO_ROOMS)),
                          ("draw.lsp", autolisp_script(d))]:
        path = os.path.join(out_dir, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        files[name] = path
    return {"summary": summary, "files": files, "validate": d.validate(), "bom": d.bom()}

def main(argv=None):
    p = argparse.ArgumentParser(prog="autocad-mcp", description="AutoCAD MCP server (DXF, zero-dependency)")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("serve", help="run MCP server on stdio")
    d = sub.add_parser("demo", help="generate sample floor plan DXF+SVG"); d.add_argument("--out", default="demo-output")
    i = sub.add_parser("inspect", help="inspect a DXF file"); i.add_argument("file")
    c = sub.add_parser("convert", help="unit conversion"); c.add_argument("value", type=float); c.add_argument("from_unit"); c.add_argument("to_unit")
    s = sub.add_parser("staircase", help="staircase calculator"); s.add_argument("floor_height_ft", type=float)
    n = sub.add_parser("parse", help="parse Bangla/English design command"); n.add_argument("text")
    r = sub.add_parser("rajuk", help="general FAR/coverage/setback guidance")
    r.add_argument("plot_katha", type=float); r.add_argument("road_width_ft", type=float); r.add_argument("floors", type=int)
    args = p.parse_args(argv)
    if args.cmd in (None, "serve"):
        serve(); return 0
    if args.cmd == "demo":
        print(json.dumps(demo(args.out), indent=2)); return 0
    if args.cmd == "inspect":
        with open(args.file, encoding="utf-8", errors="replace") as fh:
            print(json.dumps(inspect_dxf(fh.read()), indent=2)); return 0
    if args.cmd == "convert":
        print(json.dumps(convert_unit(args.value, args.from_unit, args.to_unit), indent=2)); return 0
    if args.cmd == "staircase":
        print(json.dumps(staircase(args.floor_height_ft), indent=2)); return 0
    if args.cmd == "parse":
        print(json.dumps(parse_command(args.text), indent=2, ensure_ascii=False)); return 0
    if args.cmd == "rajuk":
        print(json.dumps(rajuk_check(args.plot_katha, args.road_width_ft, args.floors), indent=2)); return 0
    return 1

if __name__ == "__main__":
    sys.exit(main())
