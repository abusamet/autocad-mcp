# Research Notes (Dec 2026)

## Existing AutoCAD MCP servers
- Several exist (e.g. puran-water/autocad-mcp, U-C4N/Autocad-MCP, GeongyeeLee/autocad-mcp):
  8 consolidated tools to 240+ tools, live AutoCAD via Windows COM/File-IPC + AutoLISP
  dispatcher, or headless DXF via the `ezdxf` dependency, P&ID/mechanical/GD&T focus.
- Gaps this project fills (original implementation, no copied code):
  1. **Zero dependencies** - stdlib Python only, DXF writer written from scratch;
     runs anywhere (Linux/macOS/Windows) with no AutoCAD and no pip installs.
  2. **Bangladesh-first**: katha/decimal units, plot layout with setbacks, RAJUK
     FAR/coverage/setback general guidance, Bangla/Banglish command parser,
     brick/cement/rod quantity takeoff + BOQ CSV.
  3. **Generative/parametric**: grid snap, wall-thickness offset, adjacency scoring,
     structural concept grid, isometric 3D preview, window/orientation hints.
- Honest trade-off: no live AutoCAD COM control; interchange is DXF + AutoLISP script.

## DXF essentials
- ASCII group-code/value pairs; sections HEADER, TABLES, BLOCKS, ENTITIES, EOF.
- R12 = AC1009: LINE, POLYLINE/VERTEX/SEQEND, CIRCLE, ARC, TEXT, INSERT; no
  LWPOLYLINE/MTEXT/HATCH; most widely readable. Default export here.
- R2000 = AC1015: adds LWPOLYLINE etc.; strict readers may require handles/tables,
  so our R2000 export is best-effort (LWPOLYLINE) and R12 is recommended.
- Sources: https://kaijuconverter.com/guides/dxf-drawing-exchange-format-autocad-guide
  https://dxfprep.com/guides/dxf-r12-vs-r2000/
  https://github.com/jaydenyu0210/archspace/blob/HEAD/docs/research/dxf-r12.md

## Bangladesh building rules (general - VERIFY OFFICIALLY)
Public summaries of Dhaka Metropolitan Building Rules 2025 / DAP 2022-2035:
- RAJUK approval: Planning Permit then Construction Permit via ECPS, then
  Occupancy Certificate. Drawings: site plan (boundary, road width, setbacks,
  coverage), floor plans/elevations/sections, FAR calculation, structural
  (BNBC 2020, registered engineer), electrical/plumbing; architect-signed.
- FAR: area/DAP FAR and road-width FAR both apply; lower governs as base.
  Own-house road FAR summaries: ~2.5 (20 ft road), 3.0 (30 ft), 3.5 (40 ft).
- Ground coverage caps by plot: 70% (<=2 katha), 67.5% (<=3), 65% (<=4),
  62.5% (<=6), 60% (<=10).
- Setbacks up to 7 storeys: front 1.5 m, sides 1.0 m, rear 1.25 m; grow with height.
- `rajuk_check` encodes only this general guidance. It is NOT approval advice:
  verify with RAJUK/ECPS, DAP land use, and a registered architect/engineer.
- Sources: https://www.conspert.com/media/blog/rajuk-building-plan-approval-process
  https://www.lvl7arch.com/blogs/rajuk-building-approval-process-in-dhaka--a-complete-step-by-step-guide-2026
  https://bdhousedesign.com/blog/rajuk-building-plan-approval-process/
  https://spaceup.com.bd/resources/duplex-house-design-bangladesh

## Existing-server sources
- https://github.com/puran-water/autocad-mcp
- https://github.com/U-C4N/Autocad-MCP
- https://glama.ai/mcp/servers/geongyeelee/autocad-mcp
