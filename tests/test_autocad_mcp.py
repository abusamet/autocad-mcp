# SPDX-License-Identifier: MIT
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from autocad_mcp.drawing import Drawing
from autocad_mcp.dxf import drawing_to_dxf, inspect_dxf
from autocad_mcp.generators import floor_plan, plot_layout, drawing_to_svg, autolisp_script
from autocad_mcp.geometry import polygon_area, polygon_perimeter, convert_unit, staircase
from autocad_mcp import advanced as adv
from autocad_mcp.tools import TOOLS, call_tool, SESSION
from autocad_mcp.server import handle
from autocad_mcp.cli import demo, DEMO_ROOMS

class DrawingTests(unittest.TestCase):
    def setUp(self): self.d = Drawing()
    def test_line(self): self.assertEqual(self.d.add_line(0,0,10,0)["added"], "LINE")
    def test_circle_bad_radius(self):
        with self.assertRaises(ValueError): self.d.add_circle(0,0,0)
    def test_arc(self): self.assertEqual(self.d.add_arc(0,0,3,0,90)["layer"], "DOOR")
    def test_rectangle(self): self.d.add_rectangle(0,0,10,12); self.assertEqual(len(self.d.entities),1)
    def test_polyline_min_points(self):
        with self.assertRaises(ValueError): self.d.add_polyline([(0,0)])
    def test_text_empty(self):
        with self.assertRaises(ValueError): self.d.add_text(0,0,"  ")
    def test_dimension_length(self):
        self.d.add_dimension(0,0,3,4); self.assertEqual(self.d.entities[0]["length"],5.0)
    def test_layer(self): self.assertIn("CUSTOM", self.d.add_layer("custom",2)["layers"])
    def test_block_insert(self):
        self.d.add_block("DOOR1",[{"type":"LINE","layer":"DOOR","x1":0,"y1":0,"x2":3,"y2":0}])
        self.assertEqual(self.d.insert_block("DOOR1",1,1)["added"],"INSERT")
    def test_insert_missing_block(self):
        with self.assertRaises(ValueError): self.d.insert_block("NOPE",0,0)
    def test_hatch(self):
        r=self.d.hatch_boundary([(0,0),(10,0),(10,10),(0,10)],spacing=2)
        self.assertTrue(r["hatched"]); self.assertGreater(r["pattern_lines"],0)
    def test_validate_empty(self): self.assertFalse(self.d.validate()["valid"])
    def test_bom(self):
        self.d.add_line(0,0,10,0); self.d.add_circle(5,5,2)
        b=self.d.bom(); self.assertEqual(b["total_entities"],2); self.assertEqual(b["line_length"],10)

class DxfTests(unittest.TestCase):
    def setUp(self):
        self.d=Drawing(); self.d.add_rectangle(0,0,20,15); self.d.add_text(2,2,"Room")
        self.d.add_circle(5,5,2); self.d.add_dimension(0,0,20,0)
    def test_r12_header(self): self.assertIn("AC1009", drawing_to_dxf(self.d))
    def test_r12_polyline(self): self.assertIn("VERTEX", drawing_to_dxf(self.d))
    def test_r2000_lwpolyline(self):
        dxf=drawing_to_dxf(self.d,"R2000"); self.assertIn("AC1015",dxf); self.assertIn("LWPOLYLINE",dxf)
    def test_inspect(self):
        info=inspect_dxf(drawing_to_dxf(self.d))
        self.assertEqual(info["version"],"AC1009"); self.assertIn("ENTITIES",info["sections"])
    def test_inspect_layers(self): self.assertIn("WALL", inspect_dxf(drawing_to_dxf(self.d))["layers"])
    def test_eof(self): self.assertTrue(drawing_to_dxf(self.d).rstrip().endswith("EOF"))

class GeneratorTests(unittest.TestCase):
    def test_floor_plan(self):
        d=Drawing(); r=floor_plan(d,DEMO_ROOMS,doors=[{"x":1,"y":1}],windows=[{"x":2,"y":0}])
        self.assertEqual(r["rooms"],5); self.assertGreater(r["total_room_area_sqft"],0)
    def test_floor_plan_empty(self):
        with self.assertRaises(ValueError): floor_plan(Drawing(),[])
    def test_plot_layout(self):
        r=plot_layout(Drawing(),45,60,setback_ft=3)
        self.assertEqual(r["plot_area_sqft"],2700); self.assertAlmostEqual(r["plot_area_katha"],3.75)
    def test_plot_setback_too_big(self):
        with self.assertRaises(ValueError): plot_layout(Drawing(),10,10,setback_ft=6)
    def test_svg(self):
        d=Drawing(); floor_plan(d,DEMO_ROOMS); self.assertIn("<svg",drawing_to_svg(d))
    def test_autolisp(self):
        d=Drawing(); d.add_line(0,0,5,5); self.assertIn("TN-DRAW",autolisp_script(d))

class GeometryTests(unittest.TestCase):
    def test_area(self): self.assertEqual(polygon_area([(0,0),(10,0),(10,10),(0,10)]),100)
    def test_perimeter(self): self.assertEqual(polygon_perimeter([(0,0),(10,0),(10,10),(0,10)]),40)
    def test_convert_katha(self): self.assertEqual(convert_unit(1,"katha","sqft")["result"],720)
    def test_convert_ft_inch(self): self.assertEqual(convert_unit(1,"ft","inch")["result"],12)
    def test_convert_bad(self):
        with self.assertRaises(ValueError): convert_unit(1,"ft","katha")
    def test_staircase(self):
        r=staircase(10); self.assertGreater(r["risers"],10); self.assertGreater(r["total_run_ft"],0)
    def test_staircase_bad(self):
        with self.assertRaises(ValueError): staircase(0)

class AdvancedTests(unittest.TestCase):
    def test_grid_snap(self): self.assertEqual(adv.grid_snap(10.3,0.5),10.5)
    def test_parametric(self):
        r=adv.parametric_rectangle(Drawing(),0.2,0.2,12,10)
        self.assertLess(r["carpet_area_sqft"],r["gross_area_sqft"])
    def test_constraints_overlap(self):
        rooms=[{"name":"A","x":0,"y":0,"width":10,"height":10},{"name":"B","x":5,"y":5,"width":10,"height":10}]
        self.assertFalse(adv.check_constraints(rooms)["ok"])
    def test_layout_score(self):
        rooms=[{"name":"Kitchen","x":0,"y":0,"width":10,"height":10},{"name":"Living","x":10,"y":0,"width":12,"height":10}]
        self.assertEqual(adv.layout_score(rooms,[{"a":"Kitchen","b":"Living","weight":2}])["score"],2)
    def test_orientation(self): self.assertTrue(adv.orientation_hints(DEMO_ROOMS)["hints"])
    def test_structural_grid(self):
        r=adv.structural_grid(Drawing(),45,60); self.assertGreater(r["columns"],4)
        self.assertLessEqual(r["span_x_ft"],15)
    def test_takeoff(self):
        r=adv.quantity_takeoff(100,floor_area_sqft=1000)
        self.assertIn("disclaimer",r); self.assertEqual(len(r["items"]),4)
    def test_boq(self):
        t=adv.quantity_takeoff(100); r=adv.boq_csv(t,{"Brick (5 inch wall, approx)":12})
        self.assertIn("TOTAL",r["csv"]); self.assertGreater(r["total_bdt"],0)
    def test_window_hints(self): self.assertEqual(len(adv.window_hints(DEMO_ROOMS)["rooms"]),5)
    def test_isometric(self): self.assertIn("3D Extrusion",adv.isometric_svg(DEMO_ROOMS))
    def test_aia(self): self.assertEqual(adv.aia_layer("wall"),"A-WALL")
    def test_audit_repair(self):
        d=Drawing(); d.add_line(0,0,0,0); d.add_line(0,0,5,0)
        r=adv.audit_repair(d); self.assertEqual(len(r["removed_entity_ids"]),1)
    def test_parse_banglish(self):
        s=adv.parse_command("3 katha plot e 2 bed room 2 bath living kitchen south facing plan")
        self.assertEqual(s["plot_katha"],3); self.assertEqual(s["bedrooms"],2); self.assertEqual(s["facing"],"south")
    def test_parse_english(self):
        s=adv.parse_command("5 katha, 3 bedroom, 2 bathroom, 2 floor")
        self.assertEqual(s["floors"],2); self.assertEqual(len(s["rooms"]),5)
    def test_rajuk(self):
        r=adv.rajuk_check(3,30,6,ground_coverage_pct=80)
        self.assertEqual(r["ground_coverage_cap_pct_general"],67.5); self.assertTrue(r["warnings"])
    def test_history_diff(self):
        d=Drawing(); d.add_line(0,0,1,1); old=list(d.entities); d.add_line(0,0,2,2)
        self.assertEqual(adv.history_diff(old,d.entities)["added"],1)

class McpTests(unittest.TestCase):
    def test_tool_count(self): self.assertGreaterEqual(len(TOOLS),35)
    def test_initialize(self):
        r=handle({"jsonrpc":"2.0","id":1,"method":"initialize"})
        self.assertEqual(r["result"]["serverInfo"]["name"],"autocad-mcp")
    def test_tools_list(self):
        r=handle({"jsonrpc":"2.0","id":2,"method":"tools/list"})
        names=[t["name"] for t in r["result"]["tools"]]; self.assertIn("floor_plan",names)
    def test_tool_call_flow(self):
        call_tool("create_drawing",{"name":"T"})
        call_tool("add_rectangle",{"x":0,"y":0,"width":10,"height":10})
        r=call_tool("export_dxf",{}); self.assertIn("AC1009",r["dxf"])
    def test_tool_error(self):
        r=handle({"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"nope","arguments":{}}})
        self.assertTrue(r["result"]["isError"])
    def test_demo(self):
        with tempfile.TemporaryDirectory() as td:
            r=demo(td); self.assertTrue(os.path.exists(r["files"]["floor_plan.dxf"]))

if __name__ == "__main__":
    unittest.main()
